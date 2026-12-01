// autofill.js - fill visible text fields on a partner form by label.
// The caller sets window.__PROFILE (see profile.example.json) and
// window.__CO (the target company) before this runs. Nothing personal is
// hard-coded here. The script never clicks submit and never ticks a box.
// It returns a report: filled fields, visible selects, empty required fields.
(() => {
  const P = window.__PROFILE || {};
  const CO = window.__CO || "your team";
  const MSG = (P.message || "").replaceAll("{company}", CO);
  const SUBJECT = (P.subject || "").replaceAll("{company}", CO);
  // Order matters: the first matching rule wins. Specific labels go first,
  // so "Email subject" gets the subject and "Tell us..." gets the message.
  const rules = [
    [/subject/i, SUBJECT],
    [/message|comment|how can we help|tell us|describe|question|inquiry|enquiry|use case/i, MSG],
    [/e-?mail/i, P.email],
    [/first.?name|given/i, P.firstName],
    [/last.?name|surname|family/i, P.lastName],
    [/linkedin/i, P.linkedin],
    [/website|\burl\b|\bdomain\b/i, P.website],
    [/company|organi[sz]ation|employer|business name/i, P.company],
    [/full.?name|your name|^name\b/i, P.fullName],
    [/phone|\bmobile\b|\btel(ephone)?\b/i, P.phone],
    [/job.?title|^title\b|\btitle$|\brole\b|position/i, P.title],
    [/\bcity\b/i, P.city],
    [/\bcountry\b/i, P.country],
  ];
  // Questions with no honest profile answer. Leave them for a person.
  const ASK = /size|employees|seats|capacity|budget|revenue|how many/i;
  const labelOf = (el) => {
    let t = el.getAttribute("aria-label") || el.placeholder || el.name || el.id || "";
    if (el.id) {
      const l = document.querySelector(`label[for="${CSS.escape(el.id)}"]`);
      if (l) t = l.innerText + " " + t;
    }
    const p = el.closest("label");
    if (p) t = p.innerText + " " + t;
    return t.replace(/\s+/g, " ").trim();
  };
  // Native setter plus events, so React and Vue forms see the value.
  const set = (el, v) => {
    const proto = el.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
    Object.getOwnPropertyDescriptor(proto, "value").set.call(el, v);
    // No blur: on some multi-step forms blur moves to the next step.
    for (const ev of ["input", "change"]) el.dispatchEvent(new Event(ev, { bubbles: true }));
  };
  const visible = (el) => {
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return el.offsetParent && r.width >= 20 && r.height >= 10 && cs.opacity !== "0" &&
      cs.visibility !== "hidden" && el.tabIndex >= 0 && !el.closest("[aria-hidden=true]");
  };
  const skipTypes = ["hidden", "checkbox", "radio", "submit", "button", "file", "search"];
  const out = [];
  document.querySelectorAll("input,textarea").forEach((el) => {
    if (!visible(el) || skipTypes.includes(el.type) || el.value) return;
    const lab = labelOf(el);
    if (/search|newsletter|subscribe/i.test(lab)) return; // never opt in
    if (ASK.test(lab)) { out.push(`${lab.slice(0, 40)} <- (ask the owner, left empty)`); return; }
    let hit = false;
    for (const [re, v] of rules) {
      if (re.test(lab)) {
        if (v) { set(el, v); out.push(`${lab.slice(0, 40)} <- ${v === MSG ? "MESSAGE" : v.length > 40 ? v.slice(0, 37) + "..." : v}`); }
        else out.push(`${lab.slice(0, 40)} <- (no profile value, left empty)`);
        hit = true;
        break;
      }
    }
    // A text area with no matching label is the message box.
    if (!hit && el.tagName === "TEXTAREA" && MSG) { set(el, MSG); out.push(`${lab.slice(0, 40)} <- MESSAGE`); }
  });
  const sel = [...document.querySelectorAll("select")].filter((s) => s.offsetParent)
    .map((s) => `${labelOf(s).slice(0, 40)}: ${[...s.options].map((o) => o.text).slice(0, 12).join(" / ")}`);
  const req = [...document.querySelectorAll("input[required],textarea[required],select[required]")]
    .filter((e) => e.offsetParent && !e.value).map((e) => `EMPTY REQ: ${labelOf(e).slice(0, 50)}`);
  // Boxes the page ticked by default. Untick opt-ins by hand; log forced ones.
  const ticked = [...document.querySelectorAll("input[type=checkbox],input[type=radio]")]
    .filter((e) => e.offsetParent && e.checked).map((e) => `PRE-TICKED: ${labelOf(e).slice(0, 50)}`);
  const unchecked = [...document.querySelectorAll("input[type=checkbox][required],input[type=radio][required]")]
    .filter((e) => e.offsetParent && !e.checked).map((e) => `REQUIRED BOX: ${labelOf(e).slice(0, 50)}`);
  return [...out, "--- selects:", ...sel, "---", ...req, ...ticked, ...unchecked].join("\n");
})()
