// Valida o período em tempo real (usa a API /salas/<id>/disponibilidade).
(function () {
  var form = document.getElementById('form-reserva');
  if (!form) return;
  var msg = document.querySelector('#estado-msg span');
  var box = document.getElementById('estado-msg');
  var chip = document.getElementById('estado-chip');
  var dur = document.getElementById('duracao');
  var timer;

  function atualizar() {
    var q = new URLSearchParams({
      data: form.data.value, inicio: form.inicio.value, fim: form.fim.value
    });
    fetch(form.dataset.api + '?' + q, { headers: { 'Accept': 'application/json' } })
      .then(function (r) { return r.json(); })
      .then(function (e) {
        msg.textContent = e.mensagem;
        dur.textContent = e.duracao;
        box.classList.toggle('bad', !e.ok);
        chip.className = 'chip ' + (e.ok ? 'ok' : 'bad');
        chip.textContent = e.ok ? 'Período livre' : 'Período ocupado';
      })
      .catch(function () { /* sem rede: o servidor valida ao submeter */ });
  }

  ['data', 'inicio', 'fim'].forEach(function (n) {
    form[n].addEventListener('input', function () {
      clearTimeout(timer);
      timer = setTimeout(atualizar, 250);
    });
  });
})();
