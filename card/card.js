(() => {
  const C = window.CARD, VOICE = window.CARD_VOICE || {};
  const $ = (id) => document.getElementById(id);
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- details ---------- */
  $('name').textContent = C.name;
  $('role').textContent = [C.role, C.city].filter(Boolean).join(', ');
  const main = C.booking || C.community;
  if (main) $('book').href = main;
  else { $('book').hidden = true; $('save').style.gridColumn = '1 / -1'; }
  for (const [label, href] of [
    ['Call', C.phone && `tel:${C.phone}`],
    ['Email', C.email && `mailto:${C.email}`],
    ['Website', C.website],
    ['Instagram', C.instagram],
    ['LinkedIn', C.linkedin],
  ]) {
    if (!href) continue;
    const a = document.createElement('a');
    a.textContent = label; a.href = href;
    if (href.startsWith('http')) { a.target = '_blank'; a.rel = 'noopener'; }
    $('links').append(a);
  }

  if (C.flip) {
    const a = document.createElement('a');
    a.className = 'flip'; a.textContent = C.flip.label; a.href = C.flip.href;
    $('links').after(a);
  }

  if (C.hologram.fullBody) document.body.classList.add('full');

  /* ---------- talking ---------- */
  const player = new Audio();
  player.preload = 'auto';
  let line = null, spans = [], starts = [], turn = 0;

  const asks = C.questions.map((q) => {
    const b = document.createElement('button');
    b.type = 'button'; b.className = 'ask'; b.textContent = q.ask;
    b.setAttribute('aria-pressed', 'false');
    b.onclick = () => (line === q ? stop() : speak(q));
    $('asks').append(b);
    return b;
  });

  // What the voice is coming from: the greeting clip if there is one, else the audio.
  const source = () => (line === C.greeting && holo.greetingClip) || player;

  function speak(l) {
    stop();
    line = l;
    const mine = ++turn;
    const words = l.text.split(' ');
    const timed = VOICE[l.id] && VOICE[l.id].words;
    starts = timed && timed.length === words.length ? timed : words.map((_, i) => i * 0.33);
    $('caption').textContent = '';
    spans = words.map((w) => {
      const s = document.createElement('span');
      s.textContent = w + ' ';
      $('caption').append(s);
      return s;
    });
    document.body.classList.add('talking');
    $('helloText').textContent = 'Stop';
    asks.forEach((b, i) => b.setAttribute('aria-pressed', String(C.questions[i] === l)));
    const s = source();
    if (s === player) player.src = l.audio;
    s.currentTime = 0;
    s.onended = () => mine === turn && stop();
    s.play().catch(() => { if (mine === turn) { stop(); say('The sound could not play. Tap again.'); } });
  }
  function stop() {
    if (!line) return;
    const s = source();
    turn++; line = null;
    s.pause();
    document.body.classList.remove('talking');
    $('helloText').textContent = 'Say hello';
    asks.forEach((b) => b.setAttribute('aria-pressed', 'false'));
  }
  $('hello').onclick = () => (line ? stop() : speak(C.greeting));

  function loudness() {
    if (!line) return 0;
    const t = source().currentTime, v = VOICE[line.id];
    spans.forEach((s, i) => s.classList.toggle('said', t >= starts[i]));
    if (source().paused) return 0;
    return v ? (v.level[Math.floor(t * 20)] || 0) / 99 : 0.5;
  }

  /* ---------- hologram ---------- */
  const holo = { greetingClip: null };
  const canvas = $('holo');
  const VERT = 'attribute vec2 p;varying vec2 v;void main(){v=p*.5+.5;v.y=1.-v.y;gl_Position=vec4(p,0.,1.);}';
  // the glow uses the page's own colours, so each side of the card has its own light
  const glsl = (name) => {
    const n = parseInt(getComputedStyle(document.documentElement).getPropertyValue(name).trim().slice(1), 16);
    return `vec3(${[n >> 16, n >> 8 & 255, n & 255].map((v) => (v / 255).toFixed(3))})`;
  };
  const FRAG = `
precision highp float;
varying vec2 v;
uniform sampler2D tex; uniform float time,voice,boot,clip,aspect,full,calm; uniform vec2 look; uniform vec2 px;
const vec3 AQUA=${glsl('--aqua')}, VIOLET=${glsl('--violet')}, BLUE=${glsl('--blue')};
const float W=1., H=1.12;                 // stage size
float hash(float n){return fract(sin(n)*43758.5453);}
vec4 pic(vec2 u){
  if(u.x<0.||u.x>1.||u.y<0.||u.y>1.) return vec4(0.);
  if(clip>.5) return vec4(texture2D(tex,vec2(u.x,u.y*.498)).rgb, texture2D(tex,vec2(u.x,.502+u.y*.498)).r);
  return texture2D(tex,u);
}
float ring(vec2 p,float r,float w){ float d=abs(length(p)-r); return smoothstep(w,0.,d); }
void main(){
  vec2 s=vec2(v.x*W,v.y*H);
  vec3 col=vec3(0.); float a=0.;
  float move=1.-calm;

  // projector disc
  float baseY=1.0;
  vec2 d=vec2(s.x-.5,(s.y-baseY)*4.4);
  float disc=smoothstep(.47,.0,length(d));
  float pulse=.75+.6*voice;
  vec3 floorC=AQUA*disc*disc*.42*pulse;
  floorC+=AQUA*ring(d,.42,.010)*.9;
  floorC+=BLUE*ring(d,.345,.022)*.65;
  float ang=atan(d.y,d.x);
  float dash=step(.45,fract((ang+time*.35*move)*3.8197));
  floorC+=VIOLET*ring(d,.385,.013)*dash*1.1;
  float wave=fract(time*.55)*.42;
  floorC+=AQUA*ring(d,wave,.03)*voice*(1.-wave/.42)*.9;
  col+=floorC*boot;

  // light rising from the disc
  float up=(baseY-s.y)/baseY;
  float spread=mix(.40,.47,clamp(up,0.,1.));
  float cone=smoothstep(spread,spread*.2,abs(s.x-.5))*smoothstep(-.02,.06,up)*exp(-up*3.4);
  float shafts=.75+.25*sin(s.x*70.+sin(time*.7*move)*2.);
  col+=mix(BLUE,AQUA,.55)*cone*shafts*(.42+.3*voice)*boot;

  // figure box: head-and-shoulders floats over the disc, full body stands on it
  float hgt=mix(.90,1.0,full), wid=hgt*aspect;
  if(wid>.96){hgt*=.96/wid; wid=.96;}
  float bob=mix(sin(time*1.1)*.006*move,0.,full);
  float top=mix(.0,baseY-hgt,full)+.008+bob;
  vec2 u=vec2((s.x-.5)/wid+.5,(s.y-top)/hgt);

  // a small turn of the head: the middle of the picture shifts more than its edges
  float bulge=exp(-dot((u-vec2(.5,.45))*vec2(2.1,1.9),(u-vec2(.5,.45))*vec2(2.1,1.9)));
  u-=look*bulge*mix(1.,.35,full);

  // brief sideways slips, as if the beam loses the signal
  float tick=floor(time*9.);
  float slip=step(.965,hash(tick))*move;
  float band=step(.72,hash(floor(u.y*22.)+tick));
  float rough=(1.-boot)*.10;
  u.x+=(hash(floor(u.y*46.)+tick*1.7)-.5)*(slip*band*.05+rough*move);

  vec4 c=pic(u);
  float split=.0016+slip*.006;
  c.r=pic(u+vec2(split,0.)).r; c.b=pic(u-vec2(split,0.)).b;
  float lum=dot(c.rgb,vec3(.3,.59,.11));
  vec3 lit=mix(BLUE*.35,AQUA*1.15,smoothstep(.05,.75,lum))+mix(vec3(1.),AQUA,.25)*pow(lum,2.2)*.75;
  vec3 src=pow(c.rgb,vec3(.78))*(1.12-.26*smoothstep(.6,.95,lum));   // brighter face, calmer whites
  vec3 body=mix(src,lit,mix(.36,.30,full))+mix(BLUE,AQUA,.3)*(1.-smoothstep(.0,.35,lum))*.20;

  // scan lines, sized to the screen so they never shimmer
  float lines=.86+.14*sin(gl_FragCoord.y*6.2832/max(3.,px.y/190.));
  float sweep=smoothstep(.05,0.,abs(fract(time*.16)*1.3-.15-u.y))*move;
  body*=lines*(.93+.22*voice)+sweep*.22;

  // glowing outline
  float e=.007;
  float near=pic(u+vec2(e,0.)).a+pic(u-vec2(e,0.)).a+pic(u+vec2(0.,e)).a+pic(u-vec2(0.,e)).a;
  float far=pic(u+vec2(.02,.012)).a+pic(u+vec2(-.02,.012)).a+pic(u+vec2(.012,-.02)).a+pic(u+vec2(-.012,-.02)).a;
  float inner=clamp(1.-near*.25,0.,1.)*c.a;
  float outer=clamp(far*.25-c.a,0.,1.);
  body+=AQUA*inner*.9;

  // arrival: drawn upward from the disc
  float front=1.-boot*1.25;
  float seen=smoothstep(front-.02,front+.10,u.y);
  float edge=smoothstep(.05,0.,abs(u.y-front-.03))*step(boot,.99);
  float fa=c.a*seen;
  col=col*(1.-fa*.85)+body*fa+AQUA*outer*.34*seen*(1.+voice)+AQUA*edge*c.a;
  a=max(fa*.94,clamp(max(col.r,max(col.g,col.b)),0.,1.)*.9);
  float dither=(hash(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))-.5)/255.;
  gl_FragColor=vec4(min(col,vec3(a>0.?1.:0.))+dither*step(.001,a),a);
}`;

  const gl = canvas.getContext('webgl', { alpha: true, premultipliedAlpha: true, antialias: false });
  let U = null, media = null, aspect = 1, isClip = false, t0 = 0;
  const sway = { x: 0, y: 0, tx: 0, ty: 0 };

  function plainPicture() { // no WebGL: show the cut-out as it is
    canvas.hidden = true;
    $('still').src = C.hologram.image; $('still').hidden = false;
    (function words() { loudness(); requestAnimationFrame(words); })();
  }
  function setup() {
    const make = (type, src) => {
      const s = gl.createShader(type);
      gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(s));
      return s;
    };
    const prog = gl.createProgram();
    gl.attachShader(prog, make(gl.VERTEX_SHADER, VERT));
    gl.attachShader(prog, make(gl.FRAGMENT_SHADER, FRAG));
    gl.linkProgram(prog); gl.useProgram(prog);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    const p = gl.getAttribLocation(prog, 'p');
    gl.enableVertexAttribArray(p); gl.vertexAttribPointer(p, 2, gl.FLOAT, false, 0, 0);
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    for (const [k, val] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE],
      [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]]) gl.texParameteri(gl.TEXTURE_2D, k, val);
    U = {};
    for (const n of ['time', 'voice', 'boot', 'clip', 'aspect', 'full', 'calm', 'look', 'px']) U[n] = gl.getUniformLocation(prog, n);
  }
  const upload = (m) => gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, m);

  function show(m, clip) {
    media = m; isClip = clip;
    aspect = clip ? m.videoWidth / (m.videoHeight / 2) : m.naturalWidth / m.naturalHeight;
    upload(m);
  }
  const loadClip = (src, loop) => new Promise((ok, no) => {
    const vid = document.createElement('video');
    vid.playsInline = true; vid.loop = loop; vid.muted = loop; vid.preload = 'auto'; vid.src = src;
    vid.onloadeddata = () => ok(vid); vid.onerror = no;
  });

  let voice = 0, idle = null;
  function frame(now) {
    requestAnimationFrame(frame);
    if (!t0) t0 = now;
    const dpr = Math.min(devicePixelRatio || 1, 2);
    const w = Math.round(canvas.clientWidth * dpr), h = Math.round(canvas.clientHeight * dpr);
    if (!w || gl.isContextLost()) return;
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; gl.viewport(0, 0, w, h); }
    const want = line === C.greeting && holo.greetingClip ? holo.greetingClip : idle;
    if (want !== media) show(want, want.tagName === 'VIDEO');
    else if (isClip && media.readyState >= 2) upload(media);

    const t = (now - t0) / 1000;
    voice += (loudness() - voice) * 0.3;
    sway.x += (sway.tx - sway.x) * 0.06; sway.y += (sway.ty - sway.y) * 0.06;
    const drift = calm || isClip ? 0 : 1;
    gl.uniform1f(U.time, calm ? 1.3 : t % 1000);
    gl.uniform1f(U.voice, voice);
    gl.uniform1f(U.boot, calm ? 1 : 1 - Math.pow(1 - Math.min(t / 1.9, 1), 2));
    gl.uniform1f(U.clip, isClip ? 1 : 0);
    gl.uniform1f(U.aspect, aspect);
    gl.uniform1f(U.full, C.hologram.fullBody ? 1 : 0);
    gl.uniform1f(U.calm, calm ? 1 : 0);
    gl.uniform2f(U.look, drift * (Math.sin(t * 0.55) * 0.010 + sway.x * 0.018),
      drift * (Math.sin(t * 0.8) * 0.004 + voice * 0.006 + sway.y * 0.010));
    gl.uniform2f(U.px, w, h);
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }

  async function start() {
    if (!gl) return plainPicture();
    try {
      setup();
      const img = new Image();
      img.src = C.hologram.image;
      await img.decode();
      idle = img;
      show(img, false);
      canvas.addEventListener('webglcontextlost', (e) => e.preventDefault());
      canvas.addEventListener('webglcontextrestored', () => { setup(); media = null; });
      requestAnimationFrame(frame);
    } catch (e) { console.warn(e); return plainPicture(); }
    if (C.hologram.idleVideo) loadClip(C.hologram.idleVideo, true).then((c) => { idle = c; return c.play(); }).catch(() => {});
    if (C.hologram.greetingVideo) loadClip(C.hologram.greetingVideo, false).then((c) => { holo.greetingClip = c; }).catch(() => {});
  }
  start();
  addEventListener('pointermove', (e) => {
    if (e.pointerType !== 'mouse') return;
    sway.tx = e.clientX / innerWidth * 2 - 1; sway.ty = e.clientY / innerHeight * 2 - 1;
  });

  /* ---------- put me in a room ---------- */
  const cam = $('camera'), stage = $('stage');
  let stream = null, hintTimer = 0, x = 0, y = 0, size = 1;
  function say(text, ms = 4500) {
    $('hint').textContent = text; $('hint').hidden = false;
    clearTimeout(hintTimer);
    hintTimer = setTimeout(() => { $('hint').hidden = true; }, ms);
  }
  const place = () => {
    stage.style.setProperty('--x', x + 'px'); stage.style.setProperty('--y', y + 'px'); stage.style.setProperty('--s', size);
  };
  $('room').onclick = async () => {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) return say('The camera is not available on this page.');
    $('room').disabled = true;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: 'environment' } }, audio: false });
      cam.srcObject = stream; cam.hidden = false;
      await cam.play();
      x = y = 0; size = 1; place();
      scrollTo(0, 0);
      document.body.classList.add('room');
      $('leave').hidden = false; $('leave').focus({ preventScroll: true });
      say('Drag to move. Pinch to resize.');
    } catch (e) {
      endCamera();
      say(e.name === 'NotFoundError' ? 'No camera was found on this device.' : 'Allow the camera for this page, then try again.');
    } finally { $('room').disabled = false; }
  };
  function endCamera() {
    if (stream) stream.getTracks().forEach((t) => t.stop());
    stream = null; cam.srcObject = null; cam.hidden = true;
  }
  function leave() {
    if (!document.body.classList.contains('room')) return;
    stop(); endCamera();
    document.body.classList.remove('room');
    $('leave').hidden = true; $('hint').hidden = true;
    $('room').focus();
  }
  $('leave').onclick = leave;
  addEventListener('keydown', (e) => e.key === 'Escape' && leave());
  addEventListener('pagehide', () => { stop(); leave(); });

  const fingers = new Map();
  const clamp = (n, lo, hi) => Math.min(hi, Math.max(lo, n));
  const gap = () => { const [a, b] = [...fingers.values()]; return Math.hypot(a.x - b.x, a.y - b.y); };
  stage.addEventListener('pointerdown', (e) => {
    if (!document.body.classList.contains('room')) return;
    stage.setPointerCapture(e.pointerId);
    fingers.set(e.pointerId, { x: e.clientX, y: e.clientY });
  });
  stage.addEventListener('pointermove', (e) => {
    const f = fingers.get(e.pointerId);
    if (!f) return;
    const before = fingers.size === 2 ? gap() : 0;
    const n = fingers.size;
    x = clamp(x + (e.clientX - f.x) / n, -innerWidth / 2, innerWidth / 2);
    y = clamp(y + (e.clientY - f.y) / n, -innerHeight / 2, innerHeight / 2);
    f.x = e.clientX; f.y = e.clientY;
    if (before) size = clamp(size * gap() / before, 0.35, 2.5);
    place();
  });
  for (const n of ['pointerup', 'pointercancel']) stage.addEventListener(n, (e) => fingers.delete(e.pointerId));
  addEventListener('wheel', (e) => {
    if (!document.body.classList.contains('room')) return;
    size = clamp(size * Math.exp(-e.deltaY * 0.001), 0.35, 2.5); place();
  }, { passive: true });
})();
