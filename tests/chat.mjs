import { WebSocket } from 'ws'
import { readFile } from 'node:fs/promises'
import assert from 'node:assert/strict'
const headers = {'device-id':'02:00:00:be:a0:01','client-id':'bear-test-01'}
const r = await fetch('http://127.0.0.1:18080/xiaozhi/ota/',{method:'POST',headers,body:'{}'})
assert.equal(r.status,200)
const {websocket} = await r.json()
assert.ok(websocket.token)
headers.authorization = 'Bearer ' + websocket.token
const socket = new WebSocket(websocket.url,{headers})
const send = data=>socket.send(JSON.stringify(data))
const format = process.env.OPUS ? 'opus' : 'pcm'
const timer = setTimeout(()=>{console.error('response timed out'); socket.terminate()},60000)
let bytes=0, done=false, stt=''
let started
const elapsed=()=> ((performance.now()-started)/1000).toFixed(2)
socket.on('open',()=>send({type:'hello',transport:'websocket',version:1,
  audio_params:{format,sample_rate:16000,channels:1,frame_duration:60}}))
socket.on('message',async (buf,binary)=>{
  if (binary) {
    if (!bytes && buf.length) console.log('first audio (s)',elapsed())
    bytes+=buf.length
    return
  }
  const m=JSON.parse(buf)
  console.log(m.type,m.state||'',m.text||'',m.audio_params||'')
  if (m.type==='hello') {
    assert.equal(m.audio_params.format,format)
    if (!process.argv[2]) {
      started=performance.now()
      send({type:'listen',state:'detect',text:process.env.QUESTION || '你叫什么名字？请用一句简短的中文回答。'})
    } else {
      const pcm=await readFile(process.argv[2])
      send({type:'listen',state:'start',mode:'manual'})
      for(let i=0;i<pcm.length;i+=1920) {
        socket.send(pcm.subarray(i,i+1920))
        await new Promise(resolve=>setTimeout(resolve,60))
      }
      started=performance.now()
      send({type:'listen',state:'stop'})
    }
  }
  if(m.type==='stt') {stt=m.text; console.log('transcribed (s)',elapsed())}
  if(m.type==='tts' && m.state==='stop') {
    done=bytes>0 && !!stt
    console.log('audio bytes',bytes)
    socket.close()
  }
})
socket.on('close',()=>{clearTimeout(timer);process.exitCode=done?0:1})
