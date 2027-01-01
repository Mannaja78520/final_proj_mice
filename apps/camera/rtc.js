// A live view too slow for the normal picture changes to H.264 video (WebRTC,
// user 2027-01-01). The hub shrinks the MJPEG picture first (fit=auto); when it
// had to, this asks for video instead and falls back to MJPEG if the video
// fails or stops. Used by the Cameras page and watch.html. Old syntax on
// purpose: watch.html runs on old Android TVs, which simply stay on MJPEG.
(function () {
  var live = [], gaveUp = {};
  window.addEventListener('pagehide', function () { live.slice().forEach(function (v) { v.stop(); }); });

  // img: the <img> showing the stream. Add '&v=' + result.id to its URL.
  // back(): show the MJPEG stream again.
  window.MiceVideo = function (img, dev, back) {
    var id = (Date.now().toString(36) + Math.random().toString(36).slice(2)).slice(0, 24);
    var pc = null, video = null, timer = null, slow = 0, tries = 0, last = -1, still = 0, showing = false;
    var able = window.fetch && window.RTCPeerConnection && RTCPeerConnection.prototype.addTransceiver &&
      !gaveUp[dev];
    var me = {id: id, stop: stop};

    function close() {
      if (pc) pc.close();
      if (video && video.parentNode) video.parentNode.removeChild(video);
      pc = video = null;
    }
    function stop() {
      clearInterval(timer);
      close();
      var at = live.indexOf(me);
      if (at >= 0) live.splice(at, 1);
    }
    function fail() {
      var was = showing;
      gaveUp[dev] = true;          // no second try until the page is opened again
      stop();
      if (was) { img.hidden = false; back(); }
    }
    function later() {             // the hub is starting the helper: ask again
      close();
      if (++tries >= 4) fail();
    }
    function begin() {
      pc = new RTCPeerConnection({iceServers: []});
      var mine = pc;
      video = document.createElement('video');
      video.muted = true; video.autoplay = true;
      video.setAttribute('playsinline', '');
      video.className = img.className;
      video.setAttribute('aria-label', img.alt);
      video.hidden = true;
      img.parentNode.insertBefore(video, img);
      video.onplaying = function () {
        if (pc !== mine) return;
        showing = true;
        video.hidden = false;
        img.hidden = true;
        img.removeAttribute('src');   // stops the MJPEG stream
      };
      mine.ontrack = function (e) {
        if (pc !== mine) return;
        video.srcObject = new MediaStream([e.track]);
        var p = video.play();
        if (p) p.catch(function () {});
      };
      mine.addTransceiver('video', {direction: 'recvonly'});
      mine.createOffer().then(function (o) { return mine.setLocalDescription(o); }).then(function () {
        return new Promise(function (done) {            // the addresses, all in one message
          var t = setTimeout(done, 1000);
          mine.onicegatheringstatechange = function () {
            if (mine.iceGatheringState === 'complete') { clearTimeout(t); done(); }
          };
        });
      }).then(function () {
        return fetch('/api/dev/cam.rtc?dev=' + encodeURIComponent(dev), {method: 'POST',
          headers: {'Content-Type': 'application/json'}, body: JSON.stringify({sdp: mine.localDescription.sdp})});
      }).then(function (r) { return r.json(); }).then(function (got) {
        if (pc !== mine) return;
        if (got.ok) return mine.setRemoteDescription({type: 'answer', sdp: got.sdp});
        if (got.starting) later(); else fail();
      }).catch(function () { if (pc === mine) fail(); });
    }
    function look() {
      if (!document.documentElement.contains(img)) return stop();      // the card was redrawn
      if (showing) {
        var seen = pc;        // the decoder's count: currentTime runs on even with no new picture
        seen.getStats().then(function (stats) {
          var n = 0;
          stats.forEach(function (r) { if (r.type === 'inbound-rtp') n += r.framesDecoded || 0; });
          if (pc !== seen) return;
          still = n === last ? still + 1 : 0;
          last = n;
          if (still >= 2) fail();                                        // 6-10 s without a new picture
        });
        return;
      }
      if (pc) { if (++still >= 5) fail(); return; }                      // never started playing
      still = 0;
      fetch('/api/dev/cam.fit?v=' + id).then(function (r) { return r.json(); }).then(function (got) {
        slow = got.step > 0 ? slow + 1 : 0;
        if (slow >= 2 && !pc && live.indexOf(me) >= 0) begin();
      }).catch(function () {});
    }
    if (able) {
      live.push(me);
      timer = setInterval(look, 3000);
    }
    return me;
  };
})();
