// declutter.js - remove cookie, consent and chat overlays that cover a
// form's submit button. It removes nodes only. It never clicks "accept".
// Returns the number of nodes removed. Add selectors as you meet new ones.
(() => {
  const selectors = [
    "#onetrust-consent-sdk",                       // OneTrust
    "#truste-consent-track", "[id^=truste]",       // TrustArc
    "#hs-eu-cookie-confirmation",                  // HubSpot banner
    "#qualified-multimodal-host",                  // Qualified chat
    "#CybotCookiebotDialog",                       // Cookiebot
    ".osano-cm-window", ".osano-cm-dialog",        // Osano
    "#usercentrics-root", "#usercentrics-cmp-ui",  // Usercentrics
    "#ketch-purposes-modal", "[id^=ketch]",        // Ketch
    "#lanyard_root",
    "[id*=cookie-banner]", "[class*=cookie-banner]",
    "[id*=consent-banner]",
  ];
  let n = 0;
  document.querySelectorAll(selectors.join(",")).forEach((e) => { e.remove(); n++; });
  return n;
})()
