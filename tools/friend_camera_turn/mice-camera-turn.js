/* MICE add-on: turn the browser camera of a page by 90 / 180 / 270 degrees (a camera mounted sideways).
   OFF until chosen: open the page once with ?cameraTurn=270 (0 turns it off again); kept per site in this browser.
   Installed and removed by tools/friend_camera_turn/install.py. Every getUserMedia video caller gets the turned picture. */
(function () {
  var KEY = "mice_camera_turn", deg = 0;
  try {
    var asked = new URLSearchParams(location.search).get("cameraTurn");
    if (asked !== null) localStorage.setItem(KEY, asked);
    deg = Number(localStorage.getItem(KEY)) || 0;
  } catch (e) { return; }
  var media = navigator.mediaDevices;
  if ([90, 180, 270].indexOf(deg) < 0 || !media || !media.getUserMedia) return;
  var open = media.getUserMedia.bind(media);
  media.getUserMedia = function (wanted) {
    return open(wanted).then(function (source) {
      var track = source.getVideoTracks()[0];
      if (!track) return source;
      var video = document.createElement("video");
      video.muted = true;
      video.playsInline = true;
      video.srcObject = source;
      return video.play().then(function () {
        var w = video.videoWidth, h = video.videoHeight, side = deg !== 180;
        var canvas = document.createElement("canvas");
        canvas.width = side ? h : w;
        canvas.height = side ? w : h;
        var pen = canvas.getContext("2d");
        function draw() {
          pen.setTransform(1, 0, 0, 1, 0, 0);
          pen.translate(canvas.width / 2, canvas.height / 2);
          pen.rotate(deg * Math.PI / 180);
          pen.drawImage(video, -w / 2, -h / 2, w, h);
        }
        draw();
        var timer = setInterval(draw, 33);
        var out = canvas.captureStream(30);
        var turned = out.getVideoTracks()[0];
        Object.defineProperty(turned, "label", { value: track.label });
        var stop = turned.stop.bind(turned);
        turned.stop = function () { clearInterval(timer); track.stop(); stop(); };
        turned.getSettings = function () {
          var s = track.getSettings();
          s.width = canvas.width;
          s.height = canvas.height;
          return s;
        };
        track.addEventListener("ended", function () {
          clearInterval(timer);
          stop();
          turned.dispatchEvent(new Event("ended"));
        });
        source.getAudioTracks().forEach(function (a) { out.addTrack(a); });
        return out;
      });
    });
  };
})();
