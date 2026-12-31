/* Getting the calculator onto a device: the offline copy (sw.js), the "Get the app" menu in
 * the header, and, inside the desktop app, opening the database Windows started it with.
 * Loaded after the page's main script, so it can use headerMenu, rOption and the engine. */
(function(){
  // The Windows installer on its own release of the public repository. A fixed tag rather than
  // "latest", so the engine release a paper cites stays the repository's latest release; point
  // this at the new tag whenever a new installer is published.
  const DESKTOP_URL = 'https://github.com/odinzen/hephaestus-mqmqa-public/releases/download/desktop-v0.8.1-5/hephaestus-mqmqa-Windows-x64-setup.exe';

  const inDesktopApp = !!window.__TAURI__;
  const installed = window.matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;

  // A double-clicked local copy (file://) cannot hold an offline copy, and the desktop app
  // already has every file on disk.
  if ('serviceWorker' in navigator && /^https?:$/.test(location.protocol) && !inDesktopApp)
    navigator.serviceWorker.register('sw.js').catch(() => {});

  const box = document.getElementById('getapp');
  if (inDesktopApp) { if (box) box.remove(); openStartupFile(); return; }
  if (!box) return;

  let promptEvent = null;   // Chrome and Edge offer their own install dialog through this event
  window.addEventListener('beforeinstallprompt', e => { e.preventDefault(); promptEvent = e; });

  const ios = /iPad|iPhone|iPod/.test(navigator.userAgent) ||
              (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  const t = HI18N.t;
  const installHelp = t(ios ? 'app.help.ios' : 'app.help');

  const menu = document.getElementById('getapp-menu');
  const open = headerMenu(box, document.getElementById('getapp-toggle'), menu);
  const items = [
    [t('app.win'), t('app.win.tip'),
     () => { window.location.href = DESKTOP_URL; }],
  ];
  if (!installed) items.push([t('app.pwa'), t('app.pwa.tip'),
     async () => {
       if (promptEvent) { promptEvent.prompt(); await promptEvent.userChoice; promptEvent = null; }
       else alert(installHelp);
     }]);
  items.forEach(([label, tip, act]) => {
    const b = rOption('gasr-opt', label, tip);
    b.setAttribute('role', 'menuitem');
    b.addEventListener('click', () => { open(false); act(); });
    menu.appendChild(b);
  });

  // The desktop app passes the file it was opened with; it goes through the upload box so it
  // meets exactly the checks an uploaded file does.
  async function openStartupFile() {
    let file;
    try { file = await window.__TAURI__.core.invoke('startup_file'); }
    catch (err) { document.getElementById('loadmsg').textContent = HI18N.t('app.openFail', {why: err}); return; }
    if (!file) return;
    for (let i = 0; i < 200 && !api; i++) await new Promise(r => setTimeout(r, 100));
    const input = document.getElementById('file'), dt = new DataTransfer();
    dt.items.add(new File([file.text], file.name));
    input.files = dt.files;
    input.dispatchEvent(new Event('change'));
  }
})();
