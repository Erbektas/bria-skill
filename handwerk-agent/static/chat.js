const T = {
  de: {fresh: "Neu", freshAsk: "Neuen Chat beginnen? Der bisherige Verlauf ist hier dann nicht mehr sichtbar.", hello: n => `Guten Tag! Ich bin der KI-Assistent von ${n}. Worum geht es: Heizung, Klima, Wasser, Solar oder Fliesen? Ein Foto hilft oft.\n\nBei Gasgeruch, Rauch oder Gefahr: Gebäude verlassen und draußen 112 anrufen.`,
    photo: "Foto", photoOn: "Foto ✓", send: "Senden", text: "Ihre Nachricht", team: "Team", wait: "Antwort wird geschrieben …", fail: "Senden fehlgeschlagen. Bitte noch einmal versuchen oder anrufen: ", limit: "Zu viele Nachrichten. Bitte rufen Sie an: ", pic: "[Foto gesendet]",
    demo: "Demo-Modus: feste Fragen, keine KI.", legal: "Sie schreiben mit einer KI. Ihre Angaben und Fotos werden zur Bearbeitung gespeichert und an unseren KI-Dienstleister übermittelt."},
  tr: {fresh: "Yeni", freshAsk: "Yeni sohbet başlatılsın mı? Eski yazışma burada artık görünmez.", hello: n => `Merhaba! Ben ${n} firmasının yapay zeka asistanıyım. Konu nedir: kombi/ısıtma, klima, su tesisatı, güneş enerjisi veya fayans? Fotoğraf çoğu zaman yardımcı olur.\n\nGaz kokusu, duman veya tehlike varsa binadan çıkın ve dışarıdan 112'yi arayın.`,
    photo: "Fotoğraf", photoOn: "Fotoğraf ✓", send: "Gönder", text: "Mesajınız", team: "Ekip", wait: "Yanıt yazılıyor …", fail: "Gönderilemedi. Lütfen tekrar deneyin veya arayın: ", limit: "Çok fazla mesaj gönderildi. Lütfen arayın: ", pic: "[Fotoğraf gönderildi]",
    demo: "Demo modu: sabit sorular, yapay zeka yok.", legal: "Bir yapay zeka ile yazışıyorsunuz. Bilgileriniz ve fotoğraflarınız işlem için saklanır ve yapay zeka hizmet sağlayıcımıza iletilir."},
  en: {fresh: "New", freshAsk: "Start a new chat? The previous conversation will no longer be visible here.", hello: n => `Hello! I am the AI assistant of ${n}. Is it about heating, AC, water, solar or tiles? A photo often helps.\n\nIf you smell gas, see smoke or are in danger: leave the building and call 112 from outside.`,
    photo: "Photo", photoOn: "Photo ✓", send: "Send", text: "Your message", team: "Team", wait: "Writing a reply …", fail: "Sending failed. Please try again or call: ", limit: "Too many messages. Please call: ", pic: "[Photo sent]",
    demo: "Demo mode: fixed questions, no AI.", legal: "You are writing with an AI. Your details and photos are stored to handle your request and passed to our AI provider."},
};
const $ = id => document.getElementById(id);
let info, photo = null, busy = false, messages = [], pending = null;
let token = localStorage.getItem("chat");
const saved = localStorage.getItem("lang") || navigator.language.slice(0, 2);
$("lang").value = T[saved] ? saved : "de";
const t = () => T[$("lang").value];

function bubble(kind, text) {
  const div = document.createElement("div");
  div.className = `msg ${kind}` + (text.startsWith("⚠️") ? " warn" : "");
  if (kind === "team") { const s = document.createElement("small"); s.textContent = t().team; div.append(s); }
  div.append(text);
  $("log").append(div);
}
function draw() {
  document.documentElement.lang = $("lang").value;
  document.title = $("name").textContent = info.name;
  $("photo").textContent = photo ? t().photoOn : t().photo;
  $("send").textContent = t().send;
  $("text").placeholder = t().text; $("text").setAttribute("aria-label", t().text);
  $("legal").textContent = t().legal; $("demo").textContent = t().demo; $("demo").hidden = !info.demo;
  $("send").disabled = busy;
  $("new").textContent = t().fresh; $("new").hidden = !messages.length; $("new").disabled = busy;
  for (const id of ["impressum", "datenschutz"]) if (info[id + "_url"]) { $(id).href = info[id + "_url"]; $(id).hidden = false; }
  $("log").replaceChildren();
  bubble("bot", t().hello(info.name));
  for (const m of messages) bubble(m.sender, [m.text, m.has_image ? t().pic : ""].filter(Boolean).join("\n"));
  if (pending !== null) { bubble("kunde", pending); bubble("bot", t().wait); }
  $("log").scrollTop = $("log").scrollHeight;
}
async function api(path, body) {
  const r = await fetch(path, body ? {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)} : {});
  if (!r.ok) throw Object.assign(new Error(r.statusText), {status: r.status});
  return r.json();
}
// Shrinking also removes the location data that phones store in photos.
async function shrink(file) {
  const bitmap = await createImageBitmap(file);
  const scale = Math.min(1, 1568 / Math.max(bitmap.width, bitmap.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.max(1, Math.round(bitmap.width * scale)); canvas.height = Math.max(1, Math.round(bitmap.height * scale));
  canvas.getContext("2d").drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  return canvas.toDataURL("image/jpeg", 0.85).split(",")[1];
}
function showError(text) { $("error").textContent = text; $("error").hidden = !text; }

$("photo").onclick = () => { if (photo) { photo = null; $("file").value = ""; draw(); } else $("file").click(); };
$("file").onchange = async () => {
  try { photo = $("file").files[0] ? await shrink($("file").files[0]) : null; showError(""); } catch { photo = null; showError(t().fail + info.telefon); }
  draw();
};
$("new").onclick = () => { if (confirm(t().freshAsk)) { token = null; messages = []; localStorage.removeItem("chat"); showError(""); draw(); } };
$("lang").onchange = () => { localStorage.setItem("lang", $("lang").value); draw(); };
$("text").onkeydown = e => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); $("form").requestSubmit(); } };
$("form").onsubmit = async e => {
  e.preventDefault();
  const text = $("text").value.trim();
  if (busy || (!text && !photo)) return;
  busy = true; showError(""); pending = [text, photo ? t().pic : ""].filter(Boolean).join("\n"); $("text").value = ""; draw();
  try {
    if (!token) { token = (await api("/api/chat", {lang: $("lang").value})).token; localStorage.setItem("chat", token); }
    messages = (await api(`/api/chat/${token}/messages`, {text, image_base64: photo})).messages;
    photo = null; $("file").value = "";
  } catch (err) {
    $("text").value = text; showError((err.status === 429 ? t().limit : t().fail) + info.telefon);
  }
  busy = false; pending = null; draw(); $("text").focus();
};
async function refresh() {
  if (!token || busy) return;
  try {
    const next = (await api(`/api/chat/${token}`)).messages;
    if (!busy && next.length !== messages.length) { messages = next; draw(); }
  } catch (err) { if (err.status === 404) { token = null; messages = []; localStorage.removeItem("chat"); draw(); } }
}
(async () => { info = await api("/api/info"); draw(); await refresh(); setInterval(refresh, 5000); })();
