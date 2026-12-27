// Turns the Python API's own description of itself into TypeScript types.
import { execFileSync } from "node:child_process";
import { writeFileSync } from "node:fs";
import openapiTS, { astToString } from "openapi-typescript";

const code = `
import json
from mockingbull.web.server import create_app
from mockingbull.web.workspaces import Demo
demo = Demo()
print(json.dumps(create_app(demo, demo).openapi()))
`;
const schema = JSON.parse(execFileSync("uv", ["run", "python", "-c", code], { cwd: "..", encoding: "utf8" }));
const header = "// Generated from the Python API by `npm run types`. Don't edit by hand.\n\n";
writeFileSync("src/lib/api-types.ts", header + astToString(await openapiTS(schema)));
