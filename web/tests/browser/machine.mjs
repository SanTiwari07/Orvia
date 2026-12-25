// What differs between Windows and the rest: where the server's Python is, and how Chrome draws in 3D.
const windows = process.platform === 'win32';
export const PYTHON = windows ? '../server/.venv/Scripts/python.exe' : '../server/.venv/bin/python';
export const ANGLE = { win32: 'd3d11', darwin: 'metal' }[process.platform] ?? 'default';
/** Windows holds on to a file for a moment after its program has stopped. */
export const REMOVE = { recursive: true, force: true, maxRetries: 20, retryDelay: 100 };
/** On Windows, Python reports every connection that Chrome drops as it closes. Only that one message is left out. */
export const withoutHangUps = (log) => (windows ? log.replace(/^.*Exception in callback _Proactor\w+\._call_connection_lost\([\s\S]*?ConnectionResetError: \[WinError 10054\].*$/gm, '') : log);
