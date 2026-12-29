// Consistency checks that JSON schemas cannot express:
// version sync (package.json = manifests of the Bedrock packs), referenced textures/models/sounds exist,
// glyph escapes in Java fonts are valid.
// Usage: node scripts/check-pack.mjs
// Exits with 1 and prints file + key for every problem.

import { existsSync, globSync, readFileSync } from "node:fs";

const errors = [];

const BEDROCK_MANIFESTS = [
    "bedrock/manifest.json",
    "bedrock-forms/manifest.json",
];

function fail(file, key, message) {
    errors.push(`${file} ${key}: ${message}`);
}

function readJson(file) {
    return JSON.parse(readFileSync(file, "utf8"));
}

/** Splits "ns:path" (namespace defaults to minecraft). */
function splitId(id) {
    const index = id.indexOf(":");
    return index < 0
        ? ["minecraft", id]
        : [id.slice(0, index), id.slice(index + 1)];
}

/** Checks that the file behind a resource location exists; vanilla (minecraft:) content is not part of the pack. */
function checkResource(file, key, id, folder, extension) {
    const [namespace, path] = splitId(id);
    if (
        namespace === "minecraft" &&
        !existsSync(`java/assets/minecraft/${folder}/${path}${extension}`)
    ) {
        return;
    }
    const target = `java/assets/${namespace}/${folder}/${path}${extension}`;
    if (!existsSync(target)) {
        fail(file, key, `"${id}" -> missing ${target}`);
    }
}

function checkVersions() {
    const [major, minor, patch] = readJson("package.json")
        .version.split(".")
        .map(Number);
    const expected = JSON.stringify([major, minor, patch]);
    for (const file of BEDROCK_MANIFESTS) {
        const manifest = readJson(file);
        const versions = [
            ["header.version", manifest.header?.version],
            ...(manifest.modules ?? []).map((module, i) => [
                `modules[${i}].version`,
                module.version,
            ]),
        ];
        for (const [key, value] of versions) {
            if (JSON.stringify(value) !== expected) {
                fail(
                    file,
                    key,
                    `${JSON.stringify(value)} differs from package.json version ${expected}`,
                );
            }
        }
    }
}

function checkModelFile(file) {
    const model = readJson(file);
    for (const [name, value] of Object.entries(model.textures ?? {})) {
        if (typeof value === "string" && !value.startsWith("#")) {
            checkResource(file, `textures.${name}`, value, "textures", ".png");
        }
    }
    if (
        typeof model.parent === "string" &&
        !model.parent.startsWith("builtin/")
    ) {
        checkResource(file, "parent", model.parent, "models", ".json");
    }
}

/** Collects every {"type": "minecraft:model", "model": ...} reference of an item definition. */
function* modelReferences(node, path) {
    if (Array.isArray(node)) {
        for (const [i, child] of node.entries())
            yield* modelReferences(child, `${path}[${i}]`);
    } else if (node && typeof node === "object") {
        for (const [key, child] of Object.entries(node)) {
            if (key === "model" && typeof child === "string")
                yield [`${path}.model`, child];
            else yield* modelReferences(child, `${path}.${key}`);
        }
    }
}

function checkItemFile(file) {
    for (const [key, id] of modelReferences(readJson(file), "")) {
        checkResource(file, key.slice(1), id, "models", ".json");
    }
}

/** Worn armor: every layer has its texture. */
function checkEquipment(file) {
    for (const [layer, textures] of Object.entries(readJson(file).layers)) {
        for (const [i, { texture }] of textures.entries()) {
            checkResource(
                file,
                `layers.${layer}[${i}]`,
                texture,
                `textures/entity/equipment/${layer}`,
                ".png",
            );
        }
    }
}

function checkSounds(file) {
    for (const [event, entry] of Object.entries(readJson(file))) {
        for (const [i, sound] of (entry.sounds ?? []).entries()) {
            const id = typeof sound === "string" ? sound : sound.name;
            checkResource(file, `${event}.sounds[${i}]`, id, "sounds", ".ogg");
        }
    }
}

/** Valid glyph definition: only \uXXXX escapes for private-use chars, equal row lengths per bitmap. */
function checkFont(file) {
    const raw = readFileSync(file, "utf8");
    if (/[-]/u.test(raw)) {
        fail(
            file,
            "chars",
            "literal private-use character; write glyphs as \\uXXXX escape",
        );
    }
    for (const match of raw.matchAll(/\\u([0-9a-zA-Z]{0,4})/g)) {
        if (!/^[0-9A-F]{4}$/.test(match[1])) {
            fail(
                file,
                "chars",
                `invalid unicode escape "\\u${match[1]}" (need 4 hex digits, uppercase)`,
            );
        }
    }
    for (const [i, provider] of readJson(file).providers.entries()) {
        const key = `providers[${i}]`;
        if (provider.type === "bitmap") {
            checkResource(file, `${key}.file`, provider.file, "textures", "");
            const lengths = new Set(
                provider.chars.map((row) => [...row].length),
            );
            if (lengths.size > 1)
                fail(file, `${key}.chars`, "rows have different glyph counts");
        } else if (provider.type === "ttf") {
            checkResource(file, `${key}.file`, provider.file, "font", "");
        }
    }
}

function checkBedrockTextures(file) {
    for (const [name, entry] of Object.entries(
        readJson(file).texture_data ?? {},
    )) {
        const paths = Array.isArray(entry.textures)
            ? entry.textures
            : [entry.textures];
        for (const path of paths) {
            const target = typeof path === "string" ? path : path?.path;
            if (
                target &&
                !["png", "tga"].some((ext) =>
                    existsSync(`bedrock/${target}.${ext}`),
                )
            ) {
                fail(
                    file,
                    `texture_data.${name}.textures`,
                    `"${target}" -> missing bedrock/${target}.png`,
                );
            }
        }
    }
}

/** Attachables: textures, geometry, animations and render controllers of the pack exist, and so do the bones they show or hide. */
function checkAttachables() {
    const bones = new Map(
        globSync("bedrock/models/entity/*.json")
            .flatMap((file) => readJson(file)["minecraft:geometry"] ?? [])
            .map((geometry) => [
                geometry.description.identifier,
                new Set(geometry.bones.map((bone) => bone.name)),
            ]),
    );
    const animations = new Set(
        globSync("bedrock/animations/*.json").flatMap((file) =>
            Object.keys(readJson(file).animations),
        ),
    );
    const controllers = new Map(
        globSync("bedrock/render_controllers/*.json").flatMap((file) =>
            Object.entries(readJson(file).render_controllers),
        ),
    );
    forEachFile("bedrock/attachables/*.json", (file) => {
        const description = readJson(file)["minecraft:attachable"].description;
        for (const [name, path] of Object.entries(description.textures)) {
            // textures/misc is from the game
            if (
                !path.startsWith("textures/misc/") &&
                !existsSync(`bedrock/${path}.png`)
            )
                fail(file, `textures.${name}`, `missing bedrock/${path}.png`);
        }
        for (const [name, id] of Object.entries(description.animations ?? {})) {
            if (id.includes("cyberente") && !animations.has(id))
                fail(file, `animations.${name}`, `"${id}" does not exist`);
        }
        for (const id of description.render_controllers) {
            if (!id.includes("cyberente")) continue;
            const controller = controllers.get(id);
            if (!controller) {
                fail(file, "render_controllers", `"${id}" does not exist`);
                continue;
            }
            const used = (controller.part_visibility ?? []).flatMap(
                Object.keys,
            );
            for (const [name, geometry] of Object.entries(
                description.geometry,
            )) {
                if (!geometry.includes("cyberente")) continue;
                for (const bone of used) {
                    if (bone !== "*" && !bones.get(geometry)?.has(bone))
                        fail(
                            file,
                            `geometry.${name}`,
                            `"${geometry}" has no bone "${bone}" for ${id}`,
                        );
                }
            }
        }
    });
}

function checkGeyserMappings(file) {
    for (const [item, definitions] of Object.entries(
        readJson(file).items ?? {},
    )) {
        for (const [i, definition] of definitions.entries()) {
            // Flag models are generated by the plugin at runtime (see the plugin's flag docs), not shipped in the pack.
            if (
                definition.model &&
                !definition.model.startsWith("cyberente:flag_")
            ) {
                checkResource(
                    file,
                    `items.${item}[${i}].model`,
                    definition.model,
                    "items",
                    ".json",
                );
            }
        }
    }
}

/** Blockstates: every model of every part or variant exists. */
function checkBlockstates(file) {
    for (const [key, id] of modelReferences(readJson(file), "")) {
        checkResource(file, key.slice(1), id, "models", ".json");
    }
}

/** Geyser only knows the textures of custom blocks by their names in terrain_texture.json. */
function checkGeyserBlocks(file) {
    const textures = readJson(
        "bedrock/textures/terrain_texture.json",
    ).texture_data;
    for (const [block, mapping] of Object.entries(readJson(file).blocks)) {
        for (const [state, override] of Object.entries(
            mapping.state_overrides,
        )) {
            for (const material of Object.values(override.material_instances)) {
                if (!(material.texture in textures)) {
                    fail(
                        file,
                        `blocks.${block}[${state}]`,
                        `"${material.texture}" is not in terrain_texture.json`,
                    );
                }
            }
        }
    }
}

function forEachFile(pattern, check) {
    for (const file of globSync(pattern).sort()) check(file);
}

/** Names that the files of one kind define, e.g. all animations of the Bedrock pack. */
function definedIn(files, namesOf) {
    return new Set(globSync(files).flatMap((file) => namesOf(readJson(file))));
}

/** Own entities of Bedrock: every texture, model, animation, controller and particle is in the pack. */
function checkClientEntities() {
    const animations = definedIn(
        "bedrock/{animations,animation_controllers}/*.json",
        (json) =>
            Object.keys(json.animations ?? json.animation_controllers ?? {}),
    );
    const models = definedIn("bedrock/models/entity/*.json", (json) =>
        (json["minecraft:geometry"] ?? []).map(
            (model) => model.description.identifier,
        ),
    );
    const controllers = definedIn("bedrock/render_controllers/*.json", (json) =>
        Object.keys(json.render_controllers),
    );
    const particles = definedIn("bedrock/particles/*.json", (json) => [
        json.particle_effect.description.identifier,
    ]);
    for (const file of globSync("bedrock/entity/*.json")) {
        const { description } = readJson(file)["minecraft:client_entity"];
        const references = [
            [
                "animations",
                Object.values(description.animations ?? {}),
                animations,
            ],
            ["geometry", Object.values(description.geometry ?? {}), models],
            [
                "render_controllers",
                (description.render_controllers ?? []).map((entry) =>
                    typeof entry === "string" ? entry : Object.keys(entry)[0],
                ),
                controllers,
            ],
            [
                "particle_effects",
                Object.values(description.particle_effects ?? {}),
                particles,
            ],
        ];
        for (const [key, names, known] of references) {
            for (const name of names) {
                if (!known.has(name))
                    fail(file, key, `"${name}" is not in the pack`);
            }
        }
        for (const texture of Object.values(description.textures ?? {})) {
            if (!existsSync(`bedrock/${texture}.png`))
                fail(file, "textures", `missing bedrock/${texture}.png`);
        }
    }
}

function main() {
    checkVersions();
    forEachFile("java/assets/*/models/**/*.json", checkModelFile);
    forEachFile("java/assets/*/items/**/*.json", checkItemFile);
    forEachFile("java/assets/*/equipment/*.json", checkEquipment);
    forEachFile("java/assets/*/sounds.json", checkSounds);
    forEachFile("java/assets/*/font/*.json", checkFont);
    forEachFile("java/assets/*/blockstates/*.json", checkBlockstates);
    forEachFile("bedrock/textures/item_texture.json", checkBedrockTextures);
    forEachFile("bedrock/textures/terrain_texture.json", checkBedrockTextures);
    checkAttachables();
    checkClientEntities();
    forEachFile("geysermc/geyser_mappings.json", checkGeyserMappings);
    forEachFile("geysermc/geyser_block_mappings.json", checkGeyserBlocks);
    if (errors.length > 0) {
        console.error(
            `${errors.length} problem(s):\n${errors.map((e) => `  ${e}`).join("\n")}`,
        );
        process.exitCode = 1;
    } else {
        console.log("pack consistency valid");
    }
}

main();
