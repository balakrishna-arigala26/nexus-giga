const { timingSafeEqual } = require('node:crypto');
const { readFileSync } = require('node:fs');
const { request } = require('node:http');
const { createServer } = require('node:https');
const { join } = require('node:path');

const state = process.env.NEXUS_STAGING_DIR;
const password = readFileSync(join(state, 'password'), 'utf8').trim();
const expected = Buffer.from('Basic ' + Buffer.from('staging:' + password).toString('base64'));

const server = createServer({
  cert: readFileSync(join(state, 'cert.pem')),
  key: readFileSync(join(state, 'key.pem')),
  minVersion: 'TLSv1.2',
}, (incoming, outgoing) => {
  const auth = Buffer.from(incoming.headers.authorization || '');
  if (auth.length !== expected.length || !timingSafeEqual(auth, expected)) {
    outgoing.writeHead(401, {
      'WWW-Authenticate': 'Basic realm="Nexus-Giga staging"',
      'Cache-Control': 'no-store',
    }).end();
    return;
  }

  const isDiagnostic = incoming.url?.split('?', 1)[0] === '/api/diagnose';
  const allowedMethods = isDiagnostic ? ['POST'] : ['GET', 'HEAD'];
  if (!allowedMethods.includes(incoming.method)) {
    outgoing.writeHead(405, { Allow: allowedMethods.join(', ') }).end();
    return;
  }

  const headers = { ...incoming.headers };
  delete headers.authorization;
  const upstream = request({
    hostname: '127.0.0.1',
    port: isDiagnostic ? 5001 : 3001,
    method: incoming.method,
    path: incoming.url,
    headers,
  }, (response) => {
    outgoing.writeHead(response.statusCode, response.headers);
    outgoing.flushHeaders();
    response.on('error', () => outgoing.destroy());
    response.pipe(outgoing);
  });
  upstream.on('error', () => {
    if (outgoing.headersSent) outgoing.destroy();
    else outgoing.writeHead(502).end();
  });
  outgoing.on('close', () => { if (!outgoing.writableEnded) upstream.destroy(); });
  incoming.pipe(upstream);
});

server.listen(8443, '127.0.0.1');
