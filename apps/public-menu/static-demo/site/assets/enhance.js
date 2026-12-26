/* Enhancement-only: scroll-spy for category tabs.
   Everything else (anchors, smooth scroll, language switcher) is CSS/native
   HTML — the page works with JS disabled. */
(function () {
  var tabs = [].slice.call(document.querySelectorAll(".menu-tab"));
  var secs = tabs.map(function (t) {
    return document.getElementById(t.getAttribute("href").slice(1));
  });
  var lock = -1;

  function setCurrent(i) {
    if (i < 0 || (tabs[i] && tabs[i].getAttribute("aria-current") === "true")) return;
    tabs.forEach(function (t, j) {
      if (j === i) t.setAttribute("aria-current", "true");
      else t.removeAttribute("aria-current");
    });
    var t = tabs[i];
    if (t && t.parentElement) {
      var left = t.offsetLeft - (t.parentElement.clientWidth - t.clientWidth) / 2;
      t.parentElement.scrollTo({ left: Math.max(0, left), behavior: "smooth" });
    }
  }

  tabs.forEach(function (t, i) {
    t.addEventListener("click", function () { setCurrent(i); lock = i; });
  });

  /* Lock the spy after a tab click: highlight + tab strip stay on the clicked
     category until the smooth scroll arrives (target top past the 30% line)
     or the user scrolls/keys themselves — then the spy resumes. */
  var ticking = false;
  function onScroll() {
    var limit = innerHeight * 0.3;
    if (lock >= 0) {
      if (secs[lock] && secs[lock].getBoundingClientRect().top <= limit) lock = -1;
      else return;
    }
    var idx = 0;
    for (var i = 0; i < secs.length; i++) {
      if (secs[i] && secs[i].getBoundingClientRect().top <= limit) idx = i;
    }
    setCurrent(idx);
  }
  function requestTick() {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(function () { ticking = false; onScroll(); });
  }
  function userScroll() { lock = -1; }
  addEventListener("wheel", userScroll, { passive: true });
  addEventListener("touchstart", userScroll, { passive: true });
  addEventListener("keydown", userScroll);
  addEventListener("scroll", requestTick, { passive: true });
  addEventListener("resize", requestTick);
  onScroll();

  var form = document.querySelector("form.reserve-form");
  if (form) {
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      form.classList.add("hidden");
      var ok = document.getElementById("reserve-success");
      if (ok) ok.classList.remove("hidden");
    });
  }
})();