(function () {
  var v = document.getElementById("trailer");
  var btns = [].slice.call(document.querySelectorAll(".tl button"));
  var note = document.getElementById("tl-note");
  function show(b) {
    note.innerHTML = "<b>" + b.dataset.when + "</b>" + b.dataset.note;
  }
  btns.forEach(function (b) {
    b.addEventListener("mouseenter", function () { show(b); });
    b.addEventListener("focus", function () { show(b); });
    b.addEventListener("click", function () {
      show(b); v.currentTime = parseFloat(b.dataset.t) + 0.01; v.play();
      v.scrollIntoView({ behavior: "smooth", block: "center" });
    });
  });
  v.addEventListener("timeupdate", function () {
    var t = v.currentTime, cur = null;
    btns.forEach(function (b) {
      var a = parseFloat(b.dataset.t), z = a + parseFloat(b.dataset.d);
      var on = t >= a && t < z; b.classList.toggle("on", on); if (on) cur = b;
    });
    if (cur && !v.paused) show(cur);
  });
})();
