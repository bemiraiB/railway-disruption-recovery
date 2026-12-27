// worker.js: runs one solver once, in the background. In: {program, files, args}. Out: {events, report} or {error}.
'use strict';
onmessage = async ({ data }) => {
  try {
    importScripts(data.program === 'solve' ? 'solve.js' : 'controller.js');
    let text = '';
    const keep = (line) => { text += line + '\n'; };
    const program = await (data.program === 'solve' ? Solve : Controller)({ print: keep, printErr: keep });
    for (const [name, content] of Object.entries(data.files)) program.FS.writeFile('/' + name, content);
    postMessage({ started: true });
    const code = program.callMain(data.args);
    if (code !== 0) throw new Error(text.trim() || 'the solver stopped with code ' + code);
    const plan = JSON.parse(program.FS.readFile('/out.json', { encoding: 'utf8' }));
    postMessage({ events: plan.events, report: JSON.parse(text) });
  } catch (error) {
    postMessage({ error: String((error && error.message) || error) });
  }
};
