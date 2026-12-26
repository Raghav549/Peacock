const vscode = require('vscode');
const path = require('node:path');
const {execFile} = require('node:child_process');

function native(name, arg, source, file) {
  const folder = vscode.workspace.getConfiguration('peacock').get('nativeDirectory');
  if (!folder || !path.isAbsolute(folder)) throw Error('Set peacock.nativeDirectory to your extracted native package.');
  const binary = path.join(folder, name + (process.platform === 'win32' ? '.exe' : ''));
  return new Promise((resolve, reject) => {
    const proc = execFile(binary, file ? [arg, file] : [arg], {timeout:30000, maxBuffer:4194304, windowsHide:true},
      (err, stdout, stderr) => err ? reject(Error(stderr || err.message)) : resolve(stdout));
    proc.stdin.on('error', reject);
    // File commands open the path themselves and may exit before a pipe write.
    if (file) proc.stdin.end();
    else proc.stdin.end(source);
  });
}
exports.activate = context => {
  const output = vscode.window.createOutputChannel('PEACOCK');
  context.subscriptions.push(output);
  context.subscriptions.push(vscode.languages.registerDocumentFormattingEditProvider('peacock', {
    async provideDocumentFormattingEdits(doc, options, token) {
      const source = doc.getText(), version = doc.version;
      const formatted = await native('peacockvm', 'प्रारूपय', source);
      if (token.isCancellationRequested || version !== doc.version || source === formatted) return [];
      return [vscode.TextEdit.replace(new vscode.Range(doc.positionAt(0), doc.positionAt(source.length)), formatted)];
    }
  }));
  for (const [id, arg] of [['check', 'परीक्षस्व'], ['inspect', 'निरीक्षस्व'], ['run', 'चालय']]) {
    context.subscriptions.push(vscode.commands.registerCommand('peacock.' + id, async () => {
      const editor = vscode.window.activeTextEditor;
      if (!editor || editor.document.languageId !== 'peacock') return;
      const doc = editor.document, version = doc.version;
      try {
        if (!vscode.workspace.isTrusted) throw Error('Use a trusted workspace for native file commands.');
        if (doc.isDirty || doc.uri.scheme !== 'file') throw Error('Save the local source before using this command.');
        const text = await native('peacockvm', arg, '', doc.uri.fsPath);
        if (version !== doc.version) throw Error('Source changed while the command was running.');
        output.clear();
        output.appendLine(arg + '  ' + doc.fileName);
        output.append(text);
        output.show(true);
      } catch (err) { vscode.window.showErrorMessage(err.message); }
    }));
  }
  context.subscriptions.push(vscode.languages.registerCompletionItemProvider('peacock', {
    async provideCompletionItems(doc, pos) {
      const prefix = doc.lineAt(pos).text.slice(0,pos.character);
      const text = doc.getText(new vscode.Range(new vscode.Position(Math.max(0,pos.line-1),0),pos));
      const lines = await native('peacock-sahayak','suggest',text);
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
      const fixed=await native('peacock-sahayak','fix',source);
      if(fixed===source) return vscode.window.showInformationMessage('No semicolon changes suggested.');
      await native('peacockvm','--emit',fixed);
      if(doc.version!==version) throw Error('Document changed. Retry the repair.');
      await editor.edit(edit=>edit.replace(new vscode.Range(doc.positionAt(0),doc.positionAt(source.length)),fixed));
    } catch(err) { vscode.window.showErrorMessage(err.message); }
  }));
};
