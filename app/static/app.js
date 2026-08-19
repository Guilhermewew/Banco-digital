// Banco Digital — front-end (vanilla JS, sem build step)
// Toda a comunicação com o back-end acontece via fetch() contra /api/*.

const state = {
  contas: [],
  clientes: [],
  contaAtual: null,
  operacao: "depositar",
};

const DIAL_CIRC = 2 * Math.PI * 104; // = 653.45

// ---------- Utilidades ----------

function formatarMoeda(valor) {
  return valor.toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function formatarCpf(cpf) {
  const d = cpf.replace(/\D/g, "");
  return d.replace(/(\d{3})(\d{3})(\d{3})(\d{2})/, "$1.$2.$3-$4");
}

function extrairMensagemErro(data) {
  const detail = data && data.detail;
  if (!detail) return "Erro inesperado.";
  if (typeof detail === "string") return detail;
  // Erros de validação do FastAPI/Pydantic vêm como uma lista de objetos
  // [{ loc: [...], msg: "...", type: "..." }, ...]
  if (Array.isArray(detail)) {
    return detail
      .map((d) => (typeof d === "string" ? d : d.msg || "Campo inválido."))
      .join(" ");
  }
  return "Erro inesperado.";
}

async function api(path, options = {}) {
  const resp = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    throw new Error(extrairMensagemErro(data));
  }
  return data;
}

function mostrarToast(mensagem, tipo = "ok") {
  const stack = document.getElementById("toast-stack");
  const el = document.createElement("div");
  el.className = `toast ${tipo === "erro" ? "erro" : ""}`;
  el.textContent = mensagem;
  stack.appendChild(el);
  setTimeout(() => el.remove(), 3800);
}

// ---------- Navegação entre views ----------

function irPara(viewId) {
  document.querySelectorAll(".view").forEach((v) => v.classList.remove("active"));
  document.getElementById(`view-${viewId}`).classList.add("active");
  document.querySelectorAll(".nav-item").forEach((n) => n.classList.remove("active"));
  const navBtn = document.querySelector(`.nav-item[data-view="${viewId}"]`);
  if (navBtn) navBtn.classList.add("active");
}

document.querySelectorAll(".nav-item").forEach((btn) => {
  btn.addEventListener("click", () => irPara(btn.dataset.view));
});

document.querySelectorAll("[data-goto]").forEach((btn) => {
  btn.addEventListener("click", () => irPara(btn.dataset.goto));
});

document.getElementById("btn-voltar").addEventListener("click", () => {
  irPara("contas");
  carregarContas();
});

document.getElementById("btn-excluir-conta").addEventListener("click", async () => {
  if (!state.contaAtual) return;
  const conta = state.contaAtual;

  const confirmado = window.confirm(
    `Excluir a conta Nº ${conta.numero} (${conta.cliente.nome})? ` +
    `Saldo atual: R$ ${formatarMoeda(conta.saldo)}. Essa ação não pode ser desfeita.`
  );
  if (!confirmado) return;

  try {
    const resp = await fetch(`/api/contas/${conta.numero}`, { method: "DELETE" });
    if (!resp.ok) {
      const data = await resp.json().catch(() => ({}));
      throw new Error(extrairMensagemErro(data));
    }
    mostrarToast(`Conta Nº ${conta.numero} excluída.`);
    state.contaAtual = null;
    irPara("contas");
    carregarContas();
  } catch (err) {
    mostrarToast(err.message, "erro");
  }
});

// ---------- Clientes ----------

async function carregarClientes() {
  state.clientes = await api("/api/clientes");
  const lista = document.getElementById("lista-clientes");
  lista.innerHTML = "";
  if (state.clientes.length === 0) {
    lista.innerHTML = '<p class="muted small">Nenhum cliente cadastrado ainda.</p>';
    return;
  }
  state.clientes.forEach((c) => {
    const item = document.createElement("div");
    item.className = "list-item";
    item.innerHTML = `<strong>${c.nome}</strong><span>${formatarCpf(c.cpf)}</span>`;
    lista.appendChild(item);
  });
}

document.getElementById("form-cliente").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.target;
  try {
    await api("/api/clientes", {
      method: "POST",
      body: JSON.stringify({
        nome: form.nome.value,
        cpf: form.cpf.value,
      }),
    });
    mostrarToast("Cliente cadastrado com sucesso.");
    form.reset();
    carregarClientes();
  } catch (err) {
    mostrarToast(err.message, "erro");
  }
});

// ---------- Nova conta ----------

document.getElementById("form-conta").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.target;
  const tipo = form.querySelector('input[name="tipo"]:checked').value;
  try {
    const conta = await api("/api/contas", {
      method: "POST",
      body: JSON.stringify({
        cpf_cliente: form.cpf_cliente.value,
        tipo,
      }),
    });
    mostrarToast(`Conta Nº ${conta.numero} aberta com sucesso.`);
    form.reset();
    irPara("contas");
    carregarContas();
  } catch (err) {
    mostrarToast(err.message, "erro");
  }
});

// ---------- Lista de contas ----------

async function carregarContas() {
  state.contas = await api("/api/contas");
  const grid = document.getElementById("conta-grid");

  if (state.contas.length === 0) {
    grid.innerHTML = `
      <div class="empty-state">
        <p>Nenhuma conta ainda.</p>
        <button class="btn btn-ghost" data-goto="nova-conta">Abrir a primeira conta</button>
      </div>`;
    grid.querySelector("[data-goto]").addEventListener("click", () => irPara("nova-conta"));
    return;
  }

  grid.innerHTML = "";
  state.contas.forEach((conta) => {
    const card = document.createElement("div");
    card.className = "conta-card";
    card.innerHTML = `
      <span class="tipo-tag">${conta.tipo}</span>
      <div class="conta-nome">${conta.cliente.nome}</div>
      <div class="conta-numero">Conta Nº ${conta.numero}</div>
      <div class="conta-saldo">R$ ${formatarMoeda(conta.saldo)}</div>
    `;
    card.addEventListener("click", () => abrirCofre(conta.numero));
    grid.appendChild(card);
  });
}

// ---------- Cofre (detalhe da conta) ----------

async function abrirCofre(numero) {
  const conta = await api(`/api/contas/${numero}`);
  state.contaAtual = conta;
  irPara("cofre");
  atualizarDial(conta, { animar: false });
  await carregarExtrato(numero);
}

function atualizarDial(conta, { animar = true } = {}) {
  document.getElementById("dial-tipo").textContent =
    conta.tipo === "corrente" ? "CONTA CORRENTE" : "CONTA POUPANÇA";
  document.getElementById("dial-sub").textContent = `Nº ${conta.numero} · ${conta.cliente.nome}`;

  const digits = document.getElementById("dial-digits");
  digits.textContent = formatarMoeda(conta.saldo);
  if (animar) {
    digits.classList.remove("rolling");
    void digits.offsetWidth; // reinicia a animação
    digits.classList.add("rolling");
  }

  // Preenchimento do dial: proporção do saldo disponível usado vs. limite total visível.
  // Usamos uma escala de referência (2x o saldo disponível ou R$1000, o que for maior)
  // só para dar sensação de "medidor" — não é um limite real de conta.
  const referencia = Math.max(conta.saldo_disponivel * 1.4, 1000);
  const proporcao = Math.max(0, Math.min(1, conta.saldo / referencia));
  const offset = DIAL_CIRC * (1 - proporcao);

  const fill = document.getElementById("dial-fill");
  fill.style.stroke = conta.saldo < 0 ? "var(--danger)" : "var(--gold)";
  fill.style.strokeDashoffset = offset;

  const caption = document.getElementById("dial-caption");
  caption.textContent =
    conta.tipo === "corrente"
      ? `Disponível com cheque especial: R$ ${formatarMoeda(conta.saldo_disponivel)}`
      : "Conta poupança · sem cheque especial";
}

async function carregarExtrato(numero) {
  const transacoes = await api(`/api/contas/${numero}/extrato`);
  const lista = document.getElementById("extrato-lista");

  if (transacoes.length === 0) {
    lista.innerHTML = '<p class="muted small">Nenhuma movimentação ainda.</p>';
    return;
  }

  const rotulos = {
    deposito: "Depósito",
    saque: "Saque",
    transferencia_enviada: "Transferência enviada",
    transferencia_recebida: "Transferência recebida",
    rendimento: "Rendimento",
  };

  const entradas = new Set(["deposito", "transferencia_recebida", "rendimento"]);

  lista.innerHTML = "";
  [...transacoes].reverse().forEach((t) => {
    const positivo = entradas.has(t.tipo);
    const item = document.createElement("div");
    item.className = "extrato-item";
    item.innerHTML = `
      <div class="extrato-desc">
        <span class="extrato-tipo">${rotulos[t.tipo] || t.tipo}</span>
        <span class="extrato-data">${t.data}</span>
      </div>
      <span class="extrato-valor ${positivo ? "positivo" : "negativo"}">
        ${positivo ? "+" : "-"} R$ ${formatarMoeda(t.valor)}
      </span>
    `;
    lista.appendChild(item);
  });
}

// ---------- Operações (depositar / sacar / transferir) ----------

document.querySelectorAll(".op-tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".op-tab").forEach((t) => t.classList.remove("active"));
    tab.classList.add("active");
    state.operacao = tab.dataset.op;

    const rotulos = { depositar: "Depositar", sacar: "Sacar", transferir: "Transferir" };
    document.getElementById("btn-operacao").textContent = `Confirmar ${rotulos[state.operacao].toLowerCase()}`;
    document.getElementById("field-destino").hidden = state.operacao !== "transferir";
    document.getElementById("op-destino").required = state.operacao === "transferir";
  });
});

document.getElementById("form-operacao").addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!state.contaAtual) return;
  const numero = state.contaAtual.numero;
  const form = e.target;
  const valor = parseFloat(form.valor.value);

  try {
    let conta;
    if (state.operacao === "depositar") {
      conta = await api(`/api/contas/${numero}/depositar`, {
        method: "POST",
        body: JSON.stringify({ valor }),
      });
      mostrarToast(`Depósito de R$ ${formatarMoeda(valor)} confirmado.`);
    } else if (state.operacao === "sacar") {
      conta = await api(`/api/contas/${numero}/sacar`, {
        method: "POST",
        body: JSON.stringify({ valor }),
      });
      mostrarToast(`Saque de R$ ${formatarMoeda(valor)} confirmado.`);
    } else {
      const numero_destino = parseInt(form.numero_destino.value, 10);
      const resultado = await api(`/api/contas/${numero}/transferir`, {
        method: "POST",
        body: JSON.stringify({ numero_destino, valor }),
      });
      conta = resultado.origem;
      mostrarToast(`Transferência de R$ ${formatarMoeda(valor)} para a conta ${numero_destino} confirmada.`);
    }

    state.contaAtual = conta;
    atualizarDial(conta);
    await carregarExtrato(numero);
    form.reset();
  } catch (err) {
    mostrarToast(err.message, "erro");
  }
});

// ---------- Inicialização ----------

(async function init() {
  try {
    await Promise.all([carregarContas(), carregarClientes()]);
  } catch (err) {
    mostrarToast("Não foi possível carregar os dados iniciais.", "erro");
  }
})();
