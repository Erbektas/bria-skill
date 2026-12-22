const L = {
  tr: {pw: "Panel şifresi", login: "Giriş", bad: "Şifre yanlış", fail: "İşlem başarısız: ", demo: "Demo modu: sabit sorular soruluyor, yapay zeka bağlı değil.", prices: "Fiyatlar örnektir. Gerçek müşteriye göndermeden önce betrieb.json içindeki fiyatları düzeltin.",
    notfall: "Acil durum", mensch: "Sizi bekleyen", termine: "Randevu onayı", angebote: "Teklif onayı", nachfassen: "Teklif takibi", wartung: "Bakım zamanı", pick: "Soldan bir kayıt seçin.", none: "Henüz kayıt yok.", back: "← Liste", unnamed: "İsimsiz",
    customer: "Kayıt", trade: "İş", problem: "Sorun", customer_name: "Ad", phone: "Telefon", email: "E-posta", address: "Adres", device: "Cihaz", error_code: "Hata kodu", details: "Ayrıntı", technician_note: "Teknisyen notu (yapay zeka tahmini)", wants_maintenance_reminder: "Bakım hatırlatma izni", reminder_consent_at: "İzin tarihi",
    appt: "Randevu", quote: "Teklif", chat: "Yazışma", ok: "Onayla", okSend: "Onayla ve gönder", no: "Reddet", remind: "Müşteriye hatırlat", net: "Net", vat: "KDV", gross: "Toplam", send: "Gönder", write: "Müşteriye yazın (bot durur)", pause: "Botu durdur", resume: "Botu devam ettir", seen: "Gördüm", calm: "Acil durumu kapat", done: "İş bitti", remindService: "Bakımı hatırlat", del: "Müşteriyi sil", sure: "Bu müşterinin tüm mesajları, fotoğrafları, teklifleri ve randevuları kalıcı olarak silinsin mi?", yes: "Evet", nope: "Hayır",
    kunde: "Müşteri", bot: "Bot", team: "Ekip", neu: "Yeni", in_arbeit: "Devam ediyor", erledigt: "Bitti", normal: "Normal", dringend: "Öncelikli", angefragt: "Onay bekliyor", bestaetigt: "Onaylandı", abgelehnt: "Reddedildi", entwurf: "Taslak", gesendet: "Gönderildi", verworfen: "İptal", angenommen: "Kabul edildi",
    menu: "Ayarlar", logout: "Çıkış yap", push: "Bildirimleri aç", pushOn: "Bildirimler açık. Deneme bildirimi gönderildi.", pushIos: "iPhone'da önce Safari'de Paylaş → Ana Ekrana Ekle deyin, sonra bu sayfayı ana ekrandaki simgeden açın.", pushNo: "Bu tarayıcı bildirimleri desteklemiyor.", pushDenied: "Bildirim izni verilmedi. Telefon ayarlarından izin verip tekrar deneyin.", qr: "Müşteri linki", share: "Linki paylaş",
    sanitaer: "Su tesisatı", heizung: "Isıtma/kombi", waermepumpe: "Isı pompası", klima: "Klima", photovoltaik: "Güneş enerjisi", fliesen: "Fayans", bad: "Banyo", sonstiges: "Diğer"},
  de: {pw: "Panel-Passwort", login: "Anmelden", bad: "Passwort falsch", fail: "Fehlgeschlagen: ", demo: "Demo-Modus: feste Fragen, keine KI verbunden.", prices: "Beispielpreise. Vor dem Versand an echte Kunden die Preise in betrieb.json anpassen.",
    notfall: "Notfall", mensch: "Wartet auf Sie", termine: "Termin freigeben", angebote: "Angebot freigeben", nachfassen: "Nachfassen", wartung: "Wartung fällig", pick: "Links einen Fall auswählen.", none: "Noch keine Fälle.", back: "← Liste", unnamed: "Ohne Namen",
    customer: "Fall", trade: "Gewerk", problem: "Problem", customer_name: "Name", phone: "Telefon", email: "E-Mail", address: "Adresse", device: "Gerät", error_code: "Fehlercode", details: "Details", technician_note: "Technikernotiz (KI-Vermutung)", wants_maintenance_reminder: "Wartungserinnerung erlaubt", reminder_consent_at: "Einwilligung am",
    appt: "Termin", quote: "Angebot", chat: "Verlauf", ok: "Bestätigen", okSend: "Freigeben und senden", no: "Ablehnen", remind: "Kunden erinnern", net: "Netto", vat: "MwSt.", gross: "Gesamt", send: "Senden", write: "An den Kunden schreiben (Bot pausiert)", pause: "Bot pausieren", resume: "Bot fortsetzen", seen: "Gesehen", calm: "Notfall aufheben", done: "Erledigt", remindService: "An Wartung erinnern", del: "Kunden löschen", sure: "Alle Nachrichten, Fotos, Angebote und Termine dieses Kunden endgültig löschen?", yes: "Ja", nope: "Nein",
    kunde: "Kunde", bot: "Bot", team: "Team", neu: "Neu", in_arbeit: "In Arbeit", erledigt: "Erledigt", normal: "Normal", dringend: "Dringend", angefragt: "Angefragt", bestaetigt: "Bestätigt", abgelehnt: "Abgelehnt", entwurf: "Entwurf", gesendet: "Gesendet", verworfen: "Verworfen", angenommen: "Angenommen",
    menu: "Einstellungen", logout: "Abmelden", push: "Benachrichtigungen einschalten", pushOn: "Benachrichtigungen sind an. Eine Testnachricht wurde gesendet.", pushIos: "Auf dem iPhone zuerst in Safari Teilen → Zum Home-Bildschirm wählen und die Seite dann über das Symbol öffnen.", pushNo: "Dieser Browser unterstützt keine Benachrichtigungen.", pushDenied: "Keine Erlaubnis. Bitte in den Telefoneinstellungen erlauben und erneut versuchen.", qr: "Link für Kunden", share: "Link teilen",
    sanitaer: "Sanitär", heizung: "Heizung", waermepumpe: "Wärmepumpe", klima: "Klima", photovoltaik: "Photovoltaik", fliesen: "Fliesen", bad: "Bad", sonstiges: "Sonstiges"},
};
const $ = id => document.getElementById(id);
let password = localStorage.getItem("pw"), data = null, open = null, filter = null, detail = null, urls = [];
$("lang").value = localStorage.getItem("panelLang") || "tr";
const t = k => L[$("lang").value][k] ?? k;
const money = c => (c / 100).toLocaleString($("lang").value, {style: "currency", currency: "EUR"});
const when = s => new Date(s).toLocaleString($("lang").value, {dateStyle: "short", timeStyle: "short"});

function el(tag, props = {}, ...children) { const e = Object.assign(document.createElement(tag), props); e.append(...children.filter(c => c !== null)); return e; }
const button = (label, onclick, className = "") => el("button", {type: "button", textContent: label, onclick, className});

async function api(path, method = "GET", body) {
  const r = await fetch("/api/owner/" + path, {method, headers: {Authorization: "Bearer " + encodeURIComponent(password), ...(body ? {"Content-Type": "application/json"} : {})}, body: body && JSON.stringify(body)});
  if (r.status === 401) { localStorage.removeItem("pw"); password = null; showLogin(true); }
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText);
  return r;
}
async function act(path, method, body) {
  try { detail = await (await api(path, method, body)).json(); $("error").hidden = true; if (method === "DELETE") { open = detail = null; } await load(); drawDetail(); }
  catch (e) { $("error").textContent = t("fail") + e.message; $("error").hidden = false; }
}
function showLogin(wrong = false) {
  $("app").hidden = true; $("login").hidden = false; $("loginTitle").textContent = t("pw"); $("loginBtn").textContent = t("login"); $("pw").setAttribute("aria-label", t("pw")); $("loginError").textContent = wrong ? t("bad") : "";
}
async function load() { data = await (await api("overview")).json(); $("login").hidden = true; $("app").hidden = false; drawList();
  // Show new messages in the open case, unless a reply is being typed.
  const current = data.cases.find(c => c.id === open), draft = document.querySelector("#detail textarea");
  if (current && detail?.case.id === open && current.updated_at !== detail.case.updated_at && !draft?.value) { detail = await (await api("cases/" + open)).json(); drawDetail(); }
}

function drawMenu() {
  $("menuBtn").textContent = t("menu"); $("logout").textContent = t("logout"); $("pushBtn").textContent = t("push"); $("qrTitle").textContent = t("qr"); $("share").textContent = t("share");
}
$("menuBtn").onclick = async () => {
  $("menu").hidden = !$("menu").hidden; $("menuBtn").setAttribute("aria-expanded", !$("menu").hidden);
  if ($("menu").hidden || $("qr").src) return;
  const info = await (await api("link")).json();
  $("qr").src = "data:image/png;base64," + info.qr_png_base64; $("qr").alt = "QR: " + info.url;
  $("link").href = $("link").textContent = info.url; $("share").hidden = !navigator.share;
};
$("share").onclick = () => navigator.share({url: $("link").href}).catch(() => {});
$("logout").onclick = () => { localStorage.removeItem("pw"); location.reload(); };
$("pushBtn").onclick = async () => {
  const say = k => { $("pushInfo").textContent = t(k); };
  const ios = /iPhone|iPad/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  if (!("serviceWorker" in navigator) || !("PushManager" in window)) return say(ios ? "pushIos" : "pushNo");
  if (await Notification.requestPermission() !== "granted") return say("pushDenied");
  try {
    const {public_key} = await (await api("push")).json();
    await navigator.serviceWorker.register("/sw.js", {scope: "/panel"});
    const registration = await navigator.serviceWorker.ready;
    const bytes = Uint8Array.from(atob(public_key.replace(/-/g, "+").replace(/_/g, "/")), c => c.charCodeAt(0));
    const subscription = await registration.pushManager.subscribe({userVisibleOnly: true, applicationServerKey: bytes});
    await api("push", "POST", {subscription: subscription.toJSON(), lang: $("lang").value});
    say("pushOn");
  } catch (e) { $("pushInfo").textContent = t("fail") + e.message; }
};
// A tapped notification opens /panel#7, also when the panel is already open.
function openFromHash() { const id = Number(location.hash.slice(1)); if (id) { history.replaceState(null, "", "/panel"); select(id); } }
window.onhashchange = () => { if (data) openFromHash(); };

function drawList() {
  drawMenu();
  document.documentElement.lang = $("lang").value;
  $("demo").textContent = t("demo"); $("demo").hidden = !data.demo; $("prices").textContent = t("prices"); $("prices").hidden = data.prices_checked;
  $("todo").replaceChildren(...Object.entries(data.todo).map(([key, ids]) => {
    const b = button("", () => { filter = filter === key ? null : key; drawList(); }, (filter === key ? "on " : "") + (key === "notfall" && ids.length ? "hot" : ""));
    b.append(el("b", {textContent: ids.length}), t(key)); b.setAttribute("aria-pressed", filter === key); return b;
  }));
  const shown = data.cases.filter(c => !filter || data.todo[filter].includes(c.id));
  $("cases").replaceChildren(...(shown.length ? shown.map(c => {
    const b = button("", () => select(c.id), "case" + (c.id === open ? " on" : ""));
    b.append(c.urgency !== "normal" ? el("i", {className: "tag " + c.urgency, textContent: t(c.urgency)}) : "", el("b", {textContent: `#${c.id} ${c.data.customer_name || t("unnamed")}`}), el("span", {textContent: [c.data.trade && t(c.data.trade), c.data.problem].filter(Boolean).join(": ") || "–"}), el("span", {textContent: `${t(c.status)}, ${when(c.updated_at)}`}));
    return b;
  }) : [el("p", {className: "legal", textContent: t("none")})]));
  if (!detail) drawDetail();
}
async function select(id) { open = id; $("panel").classList.add("open"); await act("cases/" + id, "GET"); }

function drawDetail() {
  urls.forEach(URL.revokeObjectURL); urls = [];
  const box = $("detail");
  if (!detail) { $("panel").classList.remove("open"); box.replaceChildren(el("p", {textContent: t("pick")})); return; }
  const {case: c, messages, appointments, quotes} = detail, path = "cases/" + c.id;
  const facts = el("dl");
  for (const key of ["trade", "problem", "device", "error_code", "details", "technician_note", "customer_name", "phone", "email", "address", "wants_maintenance_reminder"])
    if (c.data[key] !== undefined && c.data[key] !== "") facts.append(el("dt", {textContent: t(key)}), el("dd", {textContent: key === "trade" ? t(c.data[key]) : c.data[key] === true ? t("yes") : c.data[key] === false ? t("nope") : c.data[key]}));
  const main = el("section", {className: "box"}, el("h2", {textContent: `#${c.id} ${c.data.customer_name || t("unnamed")}`}), el("span", {className: "tag " + c.urgency, textContent: t(c.urgency)}), el("span", {className: "tag", textContent: t(c.status)}), c.needs_human ? el("p", {textContent: "→ " + c.needs_human}) : null, facts,
    el("div", {className: "row"},
      c.needs_human ? button(t("seen"), () => act(path, "PATCH", {seen: true})) : null,
      c.urgency === "notfall" ? button(t("calm"), () => act(path, "PATCH", {urgency: "dringend", seen: true})) : null,
      button(t(c.bot_paused ? "resume" : "pause"), () => act(path, "PATCH", {bot_paused: !c.bot_paused})),
      c.status !== "erledigt" ? button(t("done"), () => act(path, "PATCH", {done: true})) : null,
      data.todo.wartung.includes(c.id) ? button(t("remindService"), () => act(path + "/maintenance", "POST"), "main") : null,
      button(t("del"), () => confirm(t("sure")) && act(path, "DELETE"), "danger")));
  const appts = appointments.map(a => el("section", {className: "box"}, el("h3", {textContent: `${t("appt")}: ${when(a.start)}`}), el("span", {className: "tag", textContent: t(a.status)}), el("p", {textContent: a.reason}),
    a.status === "angefragt" ? el("div", {className: "row"}, button(t("ok"), () => act("appointments/" + a.id, "POST", {approve: true}), "main"), button(t("no"), () => act("appointments/" + a.id, "POST", {approve: false}))) : null));
  const offers = quotes.map(q => {
    const table = el("table");
    for (const i of q.items) table.append(el("tr", {}, el("td", {textContent: `${i.name} (${i.quantity} ${i.unit} × ${money(i.unit_cents)})`}), el("td", {textContent: money(i.total_cents)})));
    for (const k of ["net", "vat", "gross"]) table.append(el("tr", {}, el("td", {textContent: t(k)}), el("td", {}, el("b", {textContent: money(q[k + "_cents"])}))));
    return el("section", {className: "box"}, el("h3", {textContent: `${t("quote")} ${q.id}`}), el("span", {className: "tag", textContent: t(q.status)}), table, q.note ? el("p", {textContent: q.note}) : null,
      q.status === "entwurf" ? el("div", {className: "row"}, button(t("okSend"), () => act("quotes/" + q.id, "POST", {approve: true}), "main"), button(t("no"), () => act("quotes/" + q.id, "POST", {approve: false}))) : null,
      q.follow_up_due ? el("div", {className: "row"}, button(t("remind"), () => act(`quotes/${q.id}/remind`, "POST"), "main")) : null);
  });
  const log = el("div", {className: "log"});
  for (const m of messages) {
    const b = el("div", {className: `msg ${m.sender}` + (m.text.startsWith("⚠️") ? " warn" : "")}, el("small", {textContent: `${t(m.sender)}, ${when(m.created_at)}`}), m.text);
    if (m.image) api("images/" + m.image).then(r => r.blob()).then(blob => { const u = URL.createObjectURL(blob); urls.push(u); b.append(el("img", {src: u, alt: ""})); }).catch(() => {});
    log.append(b);
  }
  const input = el("textarea", {rows: 2, maxLength: 3000, placeholder: t("write")}); input.setAttribute("aria-label", t("write"));
  const chat = el("section", {className: "box"}, el("h3", {textContent: t("chat")}), log, el("div", {className: "send"}, input, button(t("send"), () => input.value.trim() && act(path + "/messages", "POST", {text: input.value.trim()}), "main")));
  box.replaceChildren(button(t("back"), () => { open = detail = null; drawList(); }, "back"), main, ...appts, ...offers, chat);
  log.scrollTop = log.scrollHeight;
}
$("login").onsubmit = e => { e.preventDefault(); password = $("pw").value; load().then(() => { localStorage.setItem("pw", password); $("pw").value = ""; openFromHash(); }).catch(() => {}); };
$("lang").onchange = () => { localStorage.setItem("panelLang", $("lang").value); drawList(); drawDetail(); };
setInterval(() => { if (password && data) load().catch(() => {}); }, 10000);
password ? load().then(openFromHash).catch(() => showLogin()) : showLogin();
