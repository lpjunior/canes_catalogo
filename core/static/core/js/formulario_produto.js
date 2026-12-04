(() => {
  const modal = document.getElementById('modal-categoria');
  const formulario = document.getElementById('formulario-categoria');
  const abrir = document.getElementById('adicionar-categoria');
  const cancelar = document.getElementById('cancelar-categoria');
  const seletor = document.querySelector('.seletor-categoria select');
  const nome = formulario.elements.namedItem('nome');
  const salvar = formulario.querySelector('[type="submit"]');
  const erros = document.getElementById('erros-categoria');
  const status = document.getElementById('status-categoria');
  let enviando = false;

  function normalizarNome(valor) {
    return valor.trim().normalize('NFC').toLocaleLowerCase('pt-BR');
  }

  function limparErros() {
    erros.replaceChildren();
    erros.hidden = true;
    nome.removeAttribute('aria-invalid');
  }

  function mostrarErros(mensagens) {
    limparErros();
    mensagens.forEach((mensagem) => {
      const item = document.createElement('li');
      item.textContent = mensagem;
      erros.append(item);
    });
    erros.hidden = false;
    nome.setAttribute('aria-invalid', 'true');
    nome.focus();
  }

  abrir.addEventListener('click', () => {
    formulario.reset();
    limparErros();
    status.textContent = '';
    modal.showModal();
  });

  cancelar.addEventListener('click', () => modal.close());
  modal.addEventListener('cancel', (event) => {
    if (enviando) event.preventDefault();
  });
  nome.addEventListener('input', limparErros);

  formulario.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (enviando) return;

    const nomeComparacao = normalizarNome(nome.value);
    const categoriaExistente = Array.from(seletor.options).some(
      (item) => item.value && normalizarNome(item.text) === nomeComparacao
    );
    if (categoriaExistente) {
      mostrarErros(['A categoria já existe.']);
      return;
    }

    const dados = new FormData(formulario);
    limparErros();
    enviando = true;
    salvar.disabled = true;
    cancelar.disabled = true;
    nome.readOnly = true;
    salvar.textContent = 'Salvando…';
    formulario.setAttribute('aria-busy', 'true');

    try {
      const resposta = await fetch(formulario.action, {
        method: 'POST',
        credentials: 'same-origin',
        headers: {
          'Accept': 'application/json',
          'X-CSRFToken': dados.get('csrfmiddlewaretoken'),
        },
        body: dados,
      });
      if (resposta.status === 400) {
        const resultado = await resposta.json();
        mostrarErros(Object.values(resultado.errors).flat());
        return;
      }
      if (!resposta.ok) throw new Error('Falha ao cadastrar categoria.');

      const { categoria } = await resposta.json();
      let opcao = Array.from(seletor.options).find(
        (item) => item.value === String(categoria.id)
      );
      if (!opcao) {
        opcao = new Option(categoria.nome, String(categoria.id));
        const proxima = Array.from(seletor.options).find(
          (item) => item.value && item.text.localeCompare(categoria.nome, 'pt-BR') > 0
        );
        seletor.add(opcao, proxima || null);
      }
      seletor.value = opcao.value;
      seletor.removeAttribute('aria-invalid');
      seletor.closest('.campo').querySelector('.errorlist')?.remove();
      seletor.dispatchEvent(new Event('change', { bubbles: true }));
      modal.close();
      seletor.focus();
      status.textContent = `Categoria “${categoria.nome}” cadastrada e selecionada.`;
    } catch {
      mostrarErros(['Não foi possível salvar a categoria. Verifique sua conexão e tente novamente.']);
    } finally {
      enviando = false;
      salvar.disabled = false;
      cancelar.disabled = false;
      nome.readOnly = false;
      salvar.textContent = 'Salvar categoria';
      formulario.removeAttribute('aria-busy');
    }
  });
})();
