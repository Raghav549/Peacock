// Exercise the extension's handlers against real binaries with a small editor API stub.
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const Module = require('node:module');
const folder = path.resolve(process.argv[2]);
const commands = new Map();
const doc = {
  version: 1, languageId: 'peacock', uri: {scheme: 'file', fsPath: path.resolve('examples/modules/main.सूत्र')},
  getText: () => 'कार्य मुख्य() {\nमुद्रय("नमस्ते");\n}\n',
  positionAt: index => index
};
let output = '', error = '', formatter;
const vscode = {
  workspace: {isTrusted: true, getConfiguration: () => ({get: () => folder})},
  window: {
    activeTextEditor: {document: doc},
    createOutputChannel: () => ({
      clear() { output = ''; }, appendLine() {}, append(text) { output += text; }, show() {}
    }),
    showErrorMessage(message) { error = message; }
  },
  languages: {
    registerCompletionItemProvider() {},
    registerDocumentFormattingEditProvider(id, handler) { formatter = handler; }
  },
  commands: {registerCommand(id, handler) { commands.set(id, handler); }},
  TextEdit: {replace: (range, text) => text},
  Range: class {}
};
const original = Module._load;
Module._load = function(id, ...args) {
  if (id === 'vscode') return vscode;
  return original.call(this, id, ...args);
};
const extension = require('../editors/vscode/extension.js');
Module._load = original;
extension.activate({subscriptions: []});
async function test() {
  assert.ok(fs.existsSync(doc.uri.fsPath));
  for (const [id, expected] of [['check', 'सिद्धम्'], ['inspect', 'CALL'], ['run', '25']]) {
    await commands.get('peacock.' + id)();
    assert.equal(error, '');
    assert.ok(output.includes(expected), output);
  }
  const edits = await formatter.provideDocumentFormattingEdits(doc, {}, {});
  assert.equal(edits[0], doc.getText().replace('मुद्रय', '    मुद्रय'));
  vscode.workspace.isTrusted = false;
  await commands.get('peacock.run')();
  assert.match(error, /trusted workspace/);
  console.log('Native editor handlers passed');
}
test().catch(e => { console.error(e); process.exitCode = 1; });
