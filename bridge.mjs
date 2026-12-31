import http from 'node:http'
import { spawn } from 'node:child_process'
import { readFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import { isIPv4 } from 'node:net'
import { WebSocketServer, WebSocket } from 'ws'

const local = '127.0.0.1'
try {
  process.loadEnvFile(fileURLToPath(new URL('.env', import.meta.url)))
} catch (err) {
  if (err.code !== 'ENOENT') throw err
}
const key = process.env.BEAR_SSH_KEY?.trim()
const host = process.env.BEAR_SSH_HOST?.trim()
if (!host || !/^(?:[\w.][\w.-]*@)?[\w][\w.-]*$/.test(host)) {
  console.error('Set BEAR_SSH_HOST in .env to your own SSH alias or user@hostname.')
  process.exit(1)
}
const device = process.env.BEAR_DEVICE?.toLowerCase()
const lan = process.env.BEAR_LAN
if ((device || lan) && !(isIPv4(lan || '') && /^(192\.168\.|10\.|172\.(1[6-9]|2\d|3[01])\.)/.test(lan)
  && /^([\da-f]{2}:){5}[\da-f]{2}$/.test(device || ''))) {
  console.error('Set both BEAR_DEVICE (Wi-Fi MAC) and BEAR_LAN (private IPv4), or leave both blank.')
  process.exit(1)
}
const port = 18080
const ota = '/xiaozhi/ota/'
const wsPath = '/xiaozhi/v1/'
const limit = 128 * 1024

async function body(req) {
  const chunks = []
  let size = 0
  for await (const chunk of req) {
    if ((size += chunk.length) > limit) throw Error('Body too large')
    chunks.push(chunk)
  }
  return Buffer.concat(chunks)
}

function serve(ip) {
  const desktop = ip === local
  const origin = 'http://' + ip + ':' + port
  function allowed(req) {
    // The ESP transport omits a non-default port in the WS Host header.
    return (req.headers.host === ip + ':' + port || (!desktop && req.headers.host === ip)) &&
      (!req.headers.origin || req.headers.origin === origin) &&
      (desktop || (device && req.headers['device-id']?.toLowerCase() === device))
  }
  const server = http.createServer(async (req,res) => {
    if (!allowed(req)) return res.writeHead(403).end()
    try {
      if (desktop && req.method === 'GET' && req.url === '/') {
        const page = await readFile(new URL('web/index.html',import.meta.url))
        return res.writeHead(200,{'Content-Type':'text/html;charset=utf-8','X-Frame-Options':'DENY'}).end(page)
      }
      if (req.method !== 'POST' || req.url !== ota) return res.writeHead(404).end()
      const headers = {'device-id':req.headers['device-id'], 'client-id':req.headers['client-id'],
        'content-type':'application/json'}
      if (!headers['device-id'] || !headers['client-id']) return res.writeHead(400).end()
      const reply = await fetch('http://127.0.0.1:18003'+ota, {
        method:'POST', headers, body:await body(req), signal:AbortSignal.timeout(6000)
      })
      const data = await reply.json()
      if (!data.websocket?.token) throw Error('OTA authentication unavailable')
      data.websocket.url = 'ws://' + ip + ':' + port + wsPath
      res.writeHead(200,{'Content-Type':'application/json','Cache-Control':'no-store'}).end(JSON.stringify(data))
    } catch { res.writeHead(502).end('Check HoneyBear SSH / OTA') }
  })
  const wsServer = new WebSocketServer({noServer:true, maxPayload:limit})
  server.on('upgrade',(req,socket,head)=>{
    if (!req.url.startsWith(wsPath)) return socket.destroy()
    const url = new URL(req.url,origin)
    if (!desktop && req.headers.origin || !allowed(req) || url.pathname !== wsPath) return socket.destroy()
    const headers = {}
    for (const name of ['device-id','client-id','authorization','protocol-version']) {
      const val = req.headers[name] || (desktop && url.searchParams.get(name))
      if (val && /^[ -~]{1,1024}$/.test(val)) headers[name] = val
    }
    if (!headers.authorization || !headers['device-id'] || !headers['client-id']) return socket.destroy()
    const remote = new WebSocket('ws://127.0.0.1:18000'+wsPath,{headers,handshakeTimeout:6000})
    remote.on('error',()=>socket.destroy())
    socket.on('error',()=>remote.terminate())
    socket.on('close',()=>remote.terminate())
    remote.once('open',()=>wsServer.handleUpgrade(req,socket,head,client=>{
      for (const [src,dst] of [[client,remote],[remote,client]]) {
        src.on('message',(data,isBinary)=>{
          if (dst.readyState === WebSocket.OPEN && dst.bufferedAmount < 1024*1024)
            dst.send(data,{binary:isBinary})
          else src.terminate()
        })
        src.on('close',()=>dst.close())
        src.on('error',()=>dst.terminate())
      }
    }))
  })
  server.listen(port,ip,()=>console.log('HoneyBear',origin))
}

let tunnel, stopping = false
function connect() {
  tunnel = spawn('ssh',['-NT','-o','IdentitiesOnly=yes','-o','BatchMode=yes',
    '-o','StrictHostKeyChecking=yes','-o','ServerAliveInterval=20','-o','ServerAliveCountMax=3',
    '-o','ExitOnForwardFailure=yes','-o','ConnectTimeout=10',...(key ? ['-i',key] : []),
    '-L','127.0.0.1:18000:127.0.0.1:18000','-L','127.0.0.1:18003:127.0.0.1:18003',host],
    {stdio:['ignore','ignore','inherit'],windowsHide:true})
  tunnel.on('exit',code=>{
    if (!stopping) { console.error('SSH exit',code); setTimeout(connect,15000) }
  })
}
for (const sig of ['SIGINT','SIGTERM','exit']) process.on(sig,()=>{
  stopping=true
  tunnel?.kill()
  if (sig!=='exit') process.exit()
})
serve(local)
if (lan) serve(lan)
connect()
