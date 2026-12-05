(() => {
  const button = document.getElementById('startScanner');
  const video = document.getElementById('qrVideo');
  const status = document.getElementById('scannerStatus');
  const placeholder = document.getElementById('cameraPlaceholder');
  if (!button || !video) return;
  let stream = null;
  let running = false;

  function tokenFromValue(value) {
    try {
      const url = new URL(value);
      const parts = url.pathname.split('/').filter(Boolean);
      return parts[0] === 'verify' && parts[1] ? parts[1] : null;
    } catch (_) { return value && value.length > 20 ? value : null; }
  }

  async function scan(detector) {
    if (!running) return;
    try {
      const codes = await detector.detect(video);
      if (codes.length) {
        const token = tokenFromValue(codes[0].rawValue);
        if (token) {
          running = false;
          stream?.getTracks().forEach((track) => track.stop());
          window.location.assign(`/verify/${encodeURIComponent(token)}`);
          return;
        }
      }
    } catch (_) { /* Retry while the video initializes. */ }
    window.setTimeout(() => scan(detector), 350);
  }

  button.addEventListener('click', async () => {
    if (!('BarcodeDetector' in window) || !navigator.mediaDevices?.getUserMedia) {
      status.textContent = 'This browser does not support built-in QR scanning. Enter the code manually below.';
      return;
    }
    try {
      const formats = await window.BarcodeDetector.getSupportedFormats();
      if (!formats.includes('qr_code')) throw new Error('QR format is unavailable');
      stream = await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'}},audio:false});
      video.srcObject = stream;
      await video.play();
      placeholder.hidden = true;
      running = true;
      button.disabled = true;
      button.textContent = 'Scanner active';
      status.textContent = 'Point the rear camera at the ePACedula QR code.';
      scan(new window.BarcodeDetector({formats:['qr_code']}));
    } catch (error) {
      status.textContent = 'Camera could not start. Allow camera permission or use manual verification.';
    }
  });
})();
