"use strict";

// Hukix for VS Code — a thin launcher over the Hukix CLI.
// Command ids and the settings namespace keep their legacy
// nexvora.* spelling so existing keybindings/settings survive.
// The agent itself lives in the terminal (that is where its approvals,
// streaming and REPL belong); this extension wires it into the editor:
// open it, review the current diff, or start a one-prompt build.

const vscode = require("vscode");

function shellQuote(text) {
  if (process.platform === "win32") {
    return "'" + text.replace(/'/g, "''") + "'";
  }
  return "'" + text.replace(/'/g, "'\\''") + "'";
}

function workspaceCwd() {
  const folders = vscode.workspace.workspaceFolders;
  return folders && folders.length ? folders[0].uri.fsPath : undefined;
}

function baseArgs() {
  const cfg = vscode.workspace.getConfiguration("nexvora");
  const args = [];
  const provider = cfg.get("provider");
  const model = cfg.get("model");
  if (provider) args.push("--provider", provider);
  if (model) args.push("--model", model);
  return args;
}

function launch(extraArgs, name) {
  const cfg = vscode.workspace.getConfiguration("nexvora");
  const command = cfg.get("command") || "hukix";
  const terminal = vscode.window.createTerminal({
    name: name || "Hukix",
    cwd: workspaceCwd(),
  });
  const parts = [command].concat(baseArgs(), extraArgs || []);
  terminal.sendText(parts.join(" "));
  terminal.show();
  return terminal;
}

function activate(context) {
  context.subscriptions.push(
    vscode.commands.registerCommand("nexvora.open", () => launch([], "Hukix"))
  );
  context.subscriptions.push(
    vscode.commands.registerCommand("nexvora.review", () =>
      launch(["--review"], "Hukix Review"))
  );
  context.subscriptions.push(
    vscode.commands.registerCommand("nexvora.buildPrompt", async () => {
      const prompt = await vscode.window.showInputBox({
        prompt: "What should Hukix build?",
        placeHolder: "e.g. a landing page for a coffee shop with pricing and contact form",
      });
      if (!prompt) return;
      launch([shellQuote(prompt)], "Hukix Build");
    })
  );
}

function deactivate() {}

module.exports = { activate, deactivate, shellQuote };
