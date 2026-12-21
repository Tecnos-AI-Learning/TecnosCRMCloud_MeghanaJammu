// Tests block-env.mjs with sample tool calls. Run it from the project folder:
//   node .claude/hooks/test-block-env.mjs
// The samples are only text. No tool runs and no .env file is opened.
import { spawnSync } from 'node:child_process';
import path from 'node:path';

const hook = path.join(import.meta.dirname, 'block-env.mjs');
const BLOCK = 2;
const ALLOW = 0;

// [expected exit code, tool name, tool input]
const tests = [
  // File tools
  [BLOCK, 'Read', { file_path: 'server/.env' }],
  [BLOCK, 'Read', { file_path: 'C:\\Users\\me\\WebApp\\server\\.env' }],
  [BLOCK, 'Read', { file_path: 'SERVER\\.ENV' }],
  [BLOCK, 'Read', { file_path: 'server/.env.local' }],
  [BLOCK, 'Edit', { file_path: 'server/.env', old_string: 'a', new_string: 'b' }],
  [BLOCK, 'Write', { file_path: 'server/.env', content: 'a' }],
  [BLOCK, 'NotebookEdit', { notebook_path: 'server/.env', new_source: 'a' }],
  [BLOCK, 'Grep', { pattern: 'DB', path: 'server/.env' }],
  [BLOCK, 'Grep', { pattern: 'DB', glob: '.env*' }],
  [BLOCK, 'Glob', { pattern: '**/.env' }],

  // Commands
  [BLOCK, 'Bash', { command: 'cat server/.env' }],
  [BLOCK, 'Bash', { command: 'cat "server/.env"' }],
  [BLOCK, 'Bash', { command: "cat 'server/.env'" }],
  [BLOCK, 'Bash', { command: 'cd server; cat .env' }],
  [BLOCK, 'Bash', { command: 'echo A=1 >>server/.env' }],
  [BLOCK, 'Bash', { command: 'cp server/.env.example server/.env' }],
  [BLOCK, 'Bash', { command: 'diff server/.env server/.env.example' }],
  [BLOCK, 'PowerShell', { command: 'Get-Content server\\.env' }],
  [BLOCK, 'PowerShell', { command: 'Get-Content "C:\\Users\\me\\WebApp\\server\\.env"' }],
  [BLOCK, 'Monitor', { command: 'tail -f server/.env' }],

  // Every name that starts with .env
  [BLOCK, 'Read', { file_path: 'server/.env_backup' }],
  [BLOCK, 'Read', { file_path: 'server/.env2' }],
  [BLOCK, 'Read', { file_path: 'server/.envrc' }],
  [BLOCK, 'Read', { file_path: 'server/.env.example.bak' }],

  // Recursive searches and wildcards: they read .env without naming it
  [BLOCK, 'Bash', { command: 'grep -r DB server' }],
  [BLOCK, 'Bash', { command: 'grep -R DB server' }],
  [BLOCK, 'Bash', { command: 'grep -rn "DB" .' }],
  [BLOCK, 'Bash', { command: 'grep -i -nr DB .' }],
  [BLOCK, 'Bash', { command: 'grep --recursive DB server' }],
  [BLOCK, 'Bash', { command: 'grep DB server -r' }],
  [BLOCK, 'Bash', { command: 'grep -E "DB|JWT" -r server' }],
  [BLOCK, 'Bash', { command: 'cd server && grep -r DB .' }],
  [BLOCK, 'PowerShell', { command: 'Get-ChildItem -Recurse | Select-String DB' }],
  [BLOCK, 'PowerShell', { command: 'gci server -r | sls DB' }],
  [BLOCK, 'Bash', { command: 'cat server/.e*' }],
  [BLOCK, 'Bash', { command: 'cat server/.en*' }],
  [BLOCK, 'PowerShell', { command: 'Get-Content server\\.en?' }],
  [BLOCK, 'Grep', { pattern: 'DB', glob: '.e*' }],

  // Allowed
  [ALLOW, 'Bash', { command: 'grep DB server/db.js' }],
  [ALLOW, 'Bash', { command: 'grep -n "error" server/index.js' }],
  [ALLOW, 'Bash', { command: 'grep -n error server/index.js | sort -r' }],
  [ALLOW, 'Bash', { command: 'grep -E "a|b" --color server/index.js' }],
  [ALLOW, 'Bash', { command: 'rm -r client/dist; grep vite client/package.json' }],
  [ALLOW, 'Bash', { command: 'git grep -n DB' }],
  [ALLOW, 'Bash', { command: 'cd server && git grep -r DB' }],
  [ALLOW, 'PowerShell', { command: 'Select-String DB server\\db.js' }],
  [ALLOW, 'PowerShell', { command: 'Get-ChildItem client\\src -Recurse' }],
  [ALLOW, 'Grep', { pattern: 'DB', path: 'server' }],
  [ALLOW, 'Read', { file_path: 'server/.env.example' }],
  [ALLOW, 'Read', { file_path: 'C:\\Users\\me\\WebApp\\server\\.env.example' }],
  [ALLOW, 'Edit', { file_path: 'server/.env.example', old_string: 'a', new_string: 'b' }],
  [ALLOW, 'Read', { file_path: 'server/env.js' }],
  [ALLOW, 'Write', { file_path: 'README.md', content: 'Copy .env.example to .env' }],
  [ALLOW, 'Grep', { pattern: '\\.env', path: 'README.md' }],
  [ALLOW, 'Bash', { command: 'cat "server/.env.example"' }],
  [ALLOW, 'Bash', { command: 'node -e "console.log(process.env.PORT)"' }],
  [ALLOW, 'Bash', { command: 'npm run dev' }],
];

let failed = 0;

function check(expected, label, input) {
  const result = spawnSync(process.execPath, [hook], { input, encoding: 'utf8' });
  const ok = result.status === expected;
  if (!ok) failed++;
  const wanted = expected === BLOCK ? 'block' : 'allow';
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${wanted}  ${label}`);
  if (!ok) console.log(`      exit code ${result.status} ${result.stderr}`);
}

for (const [expected, tool_name, tool_input] of tests) {
  const input = JSON.stringify({ tool_name, tool_input });
  check(expected, `${tool_name} ${JSON.stringify(tool_input)}`, input);
}
check(BLOCK, 'broken JSON', '{ not json');
check(BLOCK, 'no tool_input', '{}');

console.log(failed ? `\n${failed} test(s) FAILED` : '\nAll tests passed');
process.exit(failed ? 1 : 0);
