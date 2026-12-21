// PreToolUse hook: stops Claude from reading or changing a .env file.
// Claude Code sends the tool call as JSON on stdin.
// Exit code 0 = no objection. Exit code 2 = block, and Claude sees the message.
//
// This script only looks at the text of the tool call. It never opens .env.
// It prevents accidents; it is not full security (a command can hide the name).
import { readFileSync } from 'node:fs';

function block(message) {
  console.error(message);
  process.exit(2);
}

// The parts of a tool call that can name a file. The text being written or
// searched for is left out, so documents may still mention .env.
function getTexts({ tool_name, tool_input }) {
  const texts = [
    tool_input.file_path, // Read, Edit, Write
    tool_input.notebook_path, // NotebookEdit
    tool_input.path, // Grep, Glob
    tool_input.glob, // Grep
    tool_input.command, // Bash, PowerShell, Monitor
  ];
  // For Glob, the pattern is a file name. For Grep, it is only the search text.
  if (tool_name === 'Glob') texts.push(tool_input.pattern);
  return texts.filter(Boolean);
}

// True for every file name that starts with .env, except .env.example.
function namesEnvFile(text) {
  // Take .env.example out first (but not .env.example.bak), then look at the rest.
  const rest = text.replace(/\.env\.example(?![\w-]|\.\w)/gi, ' ');
  // No letter or digit before the dot, so process.env is fine.
  return /(?<!\w)\.env/i.test(rest);
}

// True for wildcards such as .e* or .en* that can match .env.
function hasEnvWildcard(text) {
  return /(?<!\w)\.en?[*?[{]/i.test(text);
}

// True for commands that search inside all files of a folder: they read .env
// without naming it.
function searchesFolder(command) {
  // PowerShell: Select-String (short: sls) together with -Recurse (short: -r)
  if (/\b(select-string|sls)\b/i.test(command) && /\s-r(ec\w*)?\b/i.test(command)) return true;

  // Look at each part of "a | b; c && d" separately, so that the -r in
  // "grep x file | sort -r" does not count. A | inside quotes is not a separator.
  const parts = command
    .replace(/"[^"]*"|'[^']*'/g, (quoted) => quoted.replace(/[|;&\n]/g, ' '))
    .split(/[|;&\n]/);

  return parts.some(
    (part) =>
      !/^\s*git\s/.test(part) && // git grep only reads files that are in git
      /\b[ef]?grep\s(.*\s)?(-[a-z0-9]*r|--\S*recurs)/i.test(part) // -r, -R, -rn, --recursive
  );
}

let texts;
let command;
try {
  const call = JSON.parse(readFileSync(0, 'utf8'));
  texts = getTexts(call);
  command = call.tool_input.command || '';
} catch {
  block('Blocked: the .env hook could not read the tool call.');
}

if (texts.some(namesEnvFile)) {
  block('Blocked: .env holds secrets, so Claude must not use it. Use .env.example instead.');
}
if (texts.some(hasEnvWildcard) || searchesFolder(command)) {
  block('Blocked: this can read .env without naming it. Use the Grep tool instead.');
}
