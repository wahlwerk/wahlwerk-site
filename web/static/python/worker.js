// The engine of wahlwerk in the browser: Python by Pyodide, the package, and the workbench.
import { loadPyodide } from './pyodide.mjs';

const votes = new Map();

async function load(address, read) {
  const response = await fetch(address);
  if (!response.ok) throw new Error(`${address}: ${response.status}`);
  return read(response);
}

async function start() {
  const [python, files] = await Promise.all([
    loadPyodide({ indexURL: new URL('.', import.meta.url).href }),
    load(new URL('wahlwerk.zip', import.meta.url), (response) => response.arrayBuffer())
  ]);
  python.unpackArchive(files, 'zip', { extractDir: '/app' });
  python.runPython("import sys; sys.path.insert(0, '/app')");
  return python.pyimport('workbench');
}

const started = start();
started.then(
  () => postMessage({ kind: 'ready', text: '' }),
  (error) => postMessage({ kind: 'failed', text: String(error) })
);

onmessage = async ({ data }) => {
  try {
    const workbench = await started;
    if (data.kind === 'draw') {
      const text = workbench.draw(data.seats, data.plan, data.left);
      postMessage({ kind: 'answer', text });
      return;
    }
    if (!votes.has(data.slug)) {
      votes.set(data.slug, await load(data.votes, (response) => response.text()));
    }
    const text = workbench.answer(data.slug, votes.get(data.slug), data.draft);
    postMessage({ kind: 'answer', text });
  } catch (error) {
    postMessage({ kind: 'failed', text: String(error) });
  }
};
