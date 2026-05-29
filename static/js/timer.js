// Conta regressiva dos jobs ativos. Quando zera, consulta /api/jobs/check
// e recarrega a pagina para refletir o resultado (materiais creditados, item criado...).
(function () {
  function fmt(s) {
    var m = Math.floor(s / 60);
    var sec = s % 60;
    return (m < 10 ? "0" : "") + m + ":" + (sec < 10 ? "0" : "") + sec;
  }

  function attach(el) {
    var remaining = parseInt(el.dataset.seconds, 10) || 0;
    var textEl = el.querySelector(".timer-text") || el;
    var done = false;

    function tick() {
      if (remaining <= 0) {
        if (done) return;
        done = true;
        el.classList.add("ready");
        textEl.textContent = "Pronto!";
        // avisa o servidor para concluir o job e recarrega
        fetch("/api/jobs/check", { method: "POST" })
          .catch(function () {})
          .finally(function () { setTimeout(function () { location.reload(); }, 800); });
        return;
      }
      textEl.textContent = fmt(remaining);
      remaining -= 1;
    }

    tick();
    setInterval(tick, 1000);
  }

  document.querySelectorAll(".timer[data-seconds]").forEach(attach);
})();
