// Links shared before the film list moved: /#deafness now lives at /films/#deafness.
if (!document.body.classList.contains("list") && location.hash.length > 1 && !document.getElementById(decodeURIComponent(location.hash.slice(1)))) location.replace("films/" + location.hash);
const all = q => [...document.querySelectorAll(q)], $ = id => document.getElementById(id), calm = matchMedia("(prefers-reduced-motion: reduce)");
const HERO = { wide: { jpg: "https://res.cloudinary.com/dlfs6onbf/image/upload/v1798194977/pscicomm-site/hero-0fc534ad.jpg", mp4: "https://res.cloudinary.com/dlfs6onbf/video/upload/v1798194979/pscicomm-site/hero-7d20c675.mp4" }, tall: { jpg: "https://res.cloudinary.com/dlfs6onbf/image/upload/v1798194977/pscicomm-site/hero-tall-2df3c510.jpg", mp4: "https://res.cloudinary.com/dlfs6onbf/video/upload/v1798194979/pscicomm-site/hero-tall-37e4a11a.mp4" } };
// Pictures and films come from Cloudinary. If one cannot load, the copy in assets/ takes over.
const spare = u => { const m = /\/pscicomm-site\/([a-z0-9-]+)-[0-9a-f]{8}\.(jpg|mp4)$/.exec(u || ""); return m && `assets/${m[1]}.${m[2]}`; };
document.addEventListener("error", e => { const t = e.target, s = (t.tagName === "IMG" || t.tagName === "VIDEO") && spare(t.src); if (!s) return; if (t.tagName === "VIDEO" && spare(t.poster)) t.poster = spare(t.poster); t.src = s; if (t.tagName === "VIDEO" && (t.id === "dv" || seen.has(t))) t.play().catch(() => {}); }, true);
// No download button in the player (controlslist in the page) and no "Save video as" on a right click.
document.addEventListener("contextmenu", e => { if (e.target.closest("video, [data-film]")) e.preventDefault(); });
const hero = $("hero"), tall = matchMedia("(max-width: 700px)"), pick = () => { const n = HERO[tall.matches ? "tall" : "wide"]; hero.poster = n.jpg; if (!calm.matches) { hero.src = n.mp4; if (!$("dlg").open) hero.play().catch(() => {}); } };
if (hero) { pick(); tall.addEventListener("change", pick); }
// Loops play only while they are on screen, and not at all if the visitor prefers less motion.
const seen = new Set(), see = new IntersectionObserver(es => es.forEach(e => { const v = e.target; if (e.isIntersecting) { seen.add(v); if (calm.matches) return; if (!v.src && v.dataset.src) v.src = v.dataset.src; if (!$("dlg").open) v.play().catch(() => {}); } else { seen.delete(v); v.pause(); } }), { rootMargin: "80px" });
[hero, ...all(".tile video")].filter(Boolean).forEach(v => see.observe(v));
const near = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.poster = e.target.dataset.poster; near.unobserve(e.target); } }), { rootMargin: "900px" });
all(".tile video").forEach(v => near.observe(v));
// Every film has its own address: the page's address plus #its-name. Opening a film puts it in the address bar.
const home = b => b.closest("[id]"), bare = () => location.pathname + location.search;
// A topic made in more than one version: the player lists them, so a visitor can switch without closing it.
const others = b => { const w = $("dw"); if (!w) return; const vs = [...home(b).querySelectorAll(".vers [data-film]")], at = b.dataset.key || home(b).id; w.hidden = !vs.length; w.replaceChildren(...vs.map(x => { const n = document.createElement("button"); n.type = "button"; n.textContent = x.textContent; n.setAttribute("aria-pressed", x.dataset.key === at); n.onclick = () => { if (n.getAttribute("aria-pressed") !== "true") { play(x); w.querySelector("[aria-pressed=true]").focus(); } }; return n; })); };
const play = b => { const v = $("dv"); if (b.dataset.poster) v.poster = b.dataset.poster; else v.removeAttribute("poster"); v.src = b.dataset.film; $("dt").textContent = home(b).querySelector("figcaption b, h3").textContent; $("dn").textContent = b.dataset.note || ""; $("dn").hidden = !b.dataset.note; $("dl").textContent = "Copy link"; history.replaceState(null, "", "#" + (b.dataset.key || home(b).id)); others(b); seen.forEach(x => x.pause()); if (hero) hero.pause(); if (!$("dlg").open) $("dlg").showModal(); v.play().catch(() => {}); };
all("[data-film]").forEach(b => b.onclick = () => play(b));
all("[data-play]").forEach(b => b.onclick = () => play(document.querySelector("#" + b.dataset.play + " [data-film]")));
$("dl").onclick = async () => { try { await navigator.clipboard.writeText(location.href); $("dl").textContent = "Link copied"; } catch { $("dl").textContent = "Copy it from the address bar"; } };
$("dx").onclick = () => $("dlg").close(); $("dlg").onclick = e => { if (e.target === $("dlg")) $("dlg").close(); };
$("dlg").onclose = () => { const v = $("dv"); v.pause(); v.removeAttribute("src"); v.removeAttribute("poster"); v.load(); history.replaceState(null, "", bare()); if (!calm.matches) seen.forEach(x => x.play().catch(() => {})); };
const fromLink = () => { const id = decodeURIComponent(location.hash.slice(1)), b = id && document.getElementById(id)?.querySelector(":scope > [data-film]") || all("[data-key]").find(x => x.dataset.key === id); if (b && !$("dlg").open) { b.scrollIntoView({ block: "center", behavior: "instant" }); play(b); } };
fromLink(); addEventListener("hashchange", fromLink);
all(".claims button").forEach(b => b.onclick = () => { all(".claims button").forEach(x => x.setAttribute("aria-pressed", x === b)); all(".src q").forEach(x => x.classList.toggle("on", x.id === b.dataset.q)); });
// Contact form: Web3Forms passes the message on by email. Its spam check loads only when the form comes near.
const cf = $("cform"), said = (t, bad) => { const s = $("said"); s.hidden = !t; s.textContent = t; s.classList.toggle("bad", !!bad); };
if (cf) {
new IntersectionObserver((es, o) => { if (!es.some(e => e.isIntersecting)) return; o.disconnect(); const s = document.createElement("script"); s.src = "https://web3forms.com/client/script.js"; s.async = true; document.body.append(s); }, { rootMargin: "500px" }).observe(cf);
cf.onsubmit = async e => { e.preventDefault(); const b = cf.querySelector("button[type=submit]"), t = cf.querySelector("[name=h-captcha-response]"); if (t && !t.value) return said("Please tick the box that says you are human, then send.", true);
  b.disabled = true; said("Sending your message."); try { const r = await (await fetch(cf.action, { method: "POST", headers: { Accept: "application/json" }, body: new FormData(cf) })).json(); if (!r.success) throw 0; cf.reset(); said("Thank you. Your message has been sent."); } catch { said("Your message was not sent. Please try again, or email info@deoyin.com.", true); } if (window.hcaptcha) try { hcaptcha.reset(); } catch {} b.disabled = false; };
}
// Only inside the studio on your own computer: the way back in.
if (["localhost", "127.0.0.1"].includes(location.hostname) && $("enter")) fetch("/api/session", { cache: "no-store" }).then(r => r.ok ? r.json() : null).then(s => { if (!s) return; const a = $("enter"); a.hidden = false; if (!s.signedIn) { a.href = "/login"; a.textContent = "Log in"; } }).catch(() => {});
