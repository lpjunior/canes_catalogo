// Seleciona os elementos do HTML
const checkbox = document.getElementById("permanecer-logado");
const mensagem = document.getElementById("ajuda-permanecer-logado");

// Define a mensagem incial
mensagem.textContent = "Marque esta opção se você deseja permanecer logado.";

// Monitora o evento de mudança do checkbox
checkbox.addEventListener("change", function () {
  
  // verifica se o checkbox está marcado
  if (checkbox.checked) {
    mensagem.textContent = "Você permanecerá logado mesmo após fechar o navegador.";
    localStorage.setItem("permanecerLogado", "true");
  }
  else {
    mensagem.textContent = "Marque esta opção se você deseja permanecer logado.";
    localStorage.removeItem("permanecerLogado");
  }
});