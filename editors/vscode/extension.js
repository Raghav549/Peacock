const vscode = require('vscode');
const path = require('node:path');
const {execFile} = require('node:child_process');

function native(name, arg, source) {
  const folder = vscode.workspace.getConfiguration('peacock').get('nativeDirectory');
  if (!folder || !path.isAbsolute(folder)) throw Error('Set peacock.nativeDirectory to your extracted native package.');
  const binary = path.join(folder, name + (process.platform === 'win32' ? '.exe' : ''));
  return new Promise((resolve, reject) => {
    const proc = execFile(binary, [arg], {timeout:10000, maxBuffer:2097152, windowsHide:true},
      (err, stdout, stderr) => err ? reject(Error(stderr || err.message)) : resolve(stdout));
    proc.stdin.on('error', reject);
    proc.stdin.end(source);
  });
}
exports.activate = context => {
  context.subscriptions.push(vscode.languages.registerCompletionItemProvider('peacock', {
    async provideCompletionItems(doc, pos) {
      const prefix = doc.lineAt(pos).text.slice(0,pos.character);
      const text = doc.getText(new vscode.Range(new vscode.Position(Math.max(0,pos.line-1),0),pos));
      const lines = await native('peacock-assist','suggest',text);
      return lines.split(/\r?\n/).filter(Boolean).map(line => {
        const item = new vscode.CompletionItem(line, vscode.CompletionItemKind.Text);
        item.range = new vscode.Range(pos.with({character:prefix.length-prefix.trimStart().length}),pos);
        return item;
      });
    }
  }));
  context.subscriptions.push(vscode.commands.registerCommand('peacock.fix', async () => {
    const editor=vscode.window.activeTextEditor;
    if (!editor || editor.document.languageId!=='peacock') return;
    const doc=editor.document, version=doc.version, source=doc.getText();
    try {
      const fixed=await native('peacock-assist','fix',source);
      if(fixed===source) return vscode.window.showInformationMessage('No semicolon changes suggested.');
      await native('peacockvm','--emit',fixed);
      if(doc.version!==version) throw Error('Document changed. Retry the repair.');
      await editor.edit(edit=>edit.replace(new vscode.Range(doc.positionAt(0),doc.positionAt(source.length)),fixed));
    } catch(err) { vscode.window.showErrorMessage(err.message); }
  }));
};
