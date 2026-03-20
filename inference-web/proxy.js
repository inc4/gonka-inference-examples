#!/usr/bin/env node
/**
 * Gonka CORS Proxy
 *
 * Forwards browser inference requests to Gonka nodes, adding CORS headers
 * so index.html can work without browser cross-origin restrictions.
 *
 * Usage:
 *   node proxy.js            # listens on http://localhost:8080
 *   node proxy.js 9000       # custom port
 *
 * In the browser UI, set "CORS Proxy" to:  http://localhost:8080
 */

const http  = require('http');
const https = require('https');
const url   = require('url');

const PORT = parseInt(process.argv[2] || '8080', 10);

const ALLOWED_NODES = new Set([
    'http://node1.gonka.ai:8000',
    'http://node2.gonka.ai:8000',
]);

const CORS_HEADERS = {
    'Access-Control-Allow-Origin':  '*',
    'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
    'Access-Control-Allow-Headers': '*',
    'Access-Control-Expose-Headers': '*',
};

http.createServer((req, res) => {
    // Always send CORS headers
    Object.entries(CORS_HEADERS).forEach(([k, v]) => res.setHeader(k, v));

    // Pre-flight
    if (req.method === 'OPTIONS') {
        res.writeHead(204);
        res.end();
        return;
    }

    const targetNode = (req.headers['x-target-node'] || '').trim().replace(/\/$/, '');

    if (!targetNode) {
        res.writeHead(400, { 'Content-Type': 'text/plain' });
        res.end('Missing X-Target-Node header');
        return;
    }

    if (!ALLOWED_NODES.has(targetNode)) {
        res.writeHead(403, { 'Content-Type': 'text/plain' });
        res.end(`Node not in allowed list: ${targetNode}\nAllowed: ${[...ALLOWED_NODES].join(', ')}`);
        return;
    }

    const parsed = url.parse(targetNode);
    const lib    = parsed.protocol === 'https:' ? https : http;

    const forwardHeaders = Object.assign({}, req.headers, {
        host: parsed.host,
    });
    // Remove proxy-only headers before forwarding
    delete forwardHeaders['x-target-node'];
    delete forwardHeaders['origin'];
    delete forwardHeaders['referer'];

    const options = {
        hostname: parsed.hostname,
        port:     parsed.port || (parsed.protocol === 'https:' ? 443 : 80),
        path:     req.url,
        method:   req.method,
        headers:  forwardHeaders,
    };

    const proxyReq = lib.request(options, proxyRes => {
        const responseHeaders = Object.assign({}, proxyRes.headers, CORS_HEADERS);
        res.writeHead(proxyRes.statusCode, responseHeaders);
        proxyRes.pipe(res, { end: true });
    });

    proxyReq.on('error', err => {
        if (!res.headersSent) {
            res.writeHead(502, { 'Content-Type': 'text/plain' });
        }
        res.end(`Proxy error: ${err.message}`);
    });

    req.pipe(proxyReq, { end: true });

}).listen(PORT, '127.0.0.1', () => {
    console.log(`Gonka CORS proxy  ->  http://localhost:${PORT}`);
    console.log(`Allowed nodes: ${[...ALLOWED_NODES].join(', ')}`);
    console.log('Set "CORS Proxy" in the UI to: http://localhost:' + PORT);
});
