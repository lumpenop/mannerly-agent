#!/usr/bin/env node
// npx entry: forwards to the Python CLI (requires python3 and the GitHub CLI).
const { spawnSync } = require("child_process");
const path = require("path");
const root = path.join(__dirname, "..");
const env = { ...process.env, PYTHONPATH: root + (process.env.PYTHONPATH ? path.delimiter + process.env.PYTHONPATH : "") };
const r = spawnSync(process.env.PYTHON || "python3", ["-m", "mannerly.cli", ...process.argv.slice(2)], { stdio: "inherit", env });
process.exit(r.status === null ? 1 : r.status);
