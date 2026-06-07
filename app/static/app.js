const API_PREFIX = "/api/v1";

const state = {
  token: localStorage.getItem("wm_token"),
  user: null,
  endpoints: [],
  channels: [],
  rules: [],
  events: [],
  deliveries: [],
  selectedSection: "overview",
};

const titles = {
  overview: ["Обзор", "Состояние входящих точек, правил и уведомлений"],
  endpoints: ["Endpoints", "Управление точками приема внешних событий"],
  channels: ["Каналы", "Slack, email и исходящие webhook-уведомления"],
  rules: ["Правила", "Условия обработки и маршрутизация уведомлений"],
  intake: ["Приемка", "Ручная отправка подписанного webhook для проверки цепочки"],
  events: ["События", "Сохраненные входящие webhook-события"],
  deliveries: ["Доставки", "Результаты отправки уведомлений"],
};

const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => Array.from(document.querySelectorAll(selector));

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function short(value, length = 34) {
  const text = String(value ?? "");
  return text.length > length ? `${text.slice(0, length)}...` : text;
}

function pretty(value) {
  return JSON.stringify(value ?? {}, null, 2);
}

function showToast(message, type = "success") {
  const toast = $("#toast");
  toast.textContent = message;
  toast.className = `toast ${type}`;
  setTimeout(() => toast.classList.add("hidden"), 3200);
}

async function parseResponse(response) {
  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json") ? await response.json() : await response.text();

  if (!response.ok) {
    const detail = typeof payload === "object" ? payload.detail || JSON.stringify(payload) : payload;
    throw new Error(detail || `HTTP ${response.status}`);
  }

  return payload;
}

async function api(path, options = {}) {
  const headers = {
    ...(options.headers || {}),
  };

  if (state.token) {
    headers.Authorization = `Bearer ${state.token}`;
  }

  if (options.body && !(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const response = await fetch(path, {
    ...options,
    headers,
  });

  return parseResponse(response);
}

function setAuthMode(mode) {
  $$("[data-auth-tab]").forEach((button) => {
    button.classList.toggle("active", button.dataset.authTab === mode);
  });
  $("#login-form").classList.toggle("hidden", mode !== "login");
  $("#register-form").classList.toggle("hidden", mode !== "register");
}

function showApp(isAuthenticated) {
  $("#auth-screen").classList.toggle("hidden", isAuthenticated);
  $("#app-screen").classList.toggle("hidden", !isAuthenticated);
}

async function login(username, password) {
  const formData = new URLSearchParams();
  formData.set("username", username);
  formData.set("password", password);

  const payload = await api("/login", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: formData,
  });

  state.token = payload.access_token;
  localStorage.setItem("wm_token", state.token);
  await bootstrap();
}

async function registerUser(data) {
  await api("/reg", {
    method: "POST",
    body: JSON.stringify(data),
  });
  showToast("Аккаунт создан. Теперь можно войти.");
  setAuthMode("login");
}

async function loadUser() {
  state.user = await api("/about_user");
  $("#current-user").textContent = `${state.user.username} · ${state.user.email}`;
}

async function loadEndpoints() {
  state.endpoints = await api(`${API_PREFIX}/endpoints`);
  renderEndpoints();
  renderEndpointSelects();
}

async function loadChannels() {
  state.channels = await api(`${API_PREFIX}/notification-channels`);
  renderChannels();
  renderRuleChannels();
}

async function loadEvents() {
  state.events = await api(`${API_PREFIX}/events`);
  renderEvents();
}

async function loadDeliveries() {
  state.deliveries = await api(`${API_PREFIX}/deliveries`);
  renderDeliveries();
}

async function loadRules() {
  const endpointId = $("#rule-endpoint-select").value || state.endpoints[0]?.id;
  if (!endpointId) {
    state.rules = [];
    renderRules();
    return;
  }

  state.rules = await api(`${API_PREFIX}/endpoints/${endpointId}/rules`);
  renderRules();
}

async function loadAll() {
  await Promise.all([loadEndpoints(), loadChannels(), loadEvents(), loadDeliveries()]);
  await loadRules();
  renderOverview();
}

async function bootstrap() {
  try {
    showApp(true);
    await loadUser();
    await loadAll();
    switchSection(state.selectedSection);
  } catch (error) {
    localStorage.removeItem("wm_token");
    state.token = null;
    showApp(false);
    showToast(error.message, "error");
  }
}

function switchSection(section) {
  state.selectedSection = section;
  const [title, subtitle] = titles[section];
  $("#section-title").textContent = title;
  $("#section-subtitle").textContent = subtitle;

  $$(".nav-item").forEach((button) => {
    button.classList.toggle("active", button.dataset.section === section);
  });

  $$(".content-section").forEach((panel) => {
    panel.classList.toggle("active", panel.id === section);
  });

  if (section === "rules") {
    loadRules().catch((error) => showToast(error.message, "error"));
  }
}

function statusBadge(value) {
  const text = String(value ?? "-");
  let type = "warn";
  if (["success", "processed", "queued", "processing", "active"].includes(text)) {
    type = "ok";
  }
  if (["failed", "queue_failed", "inactive"].includes(text)) {
    type = "bad";
  }
  return `<span class="status ${type}">${escapeHtml(text)}</span>`;
}

function endpointUrl(endpoint) {
  return `${window.location.origin}${API_PREFIX}/webhooks/${endpoint.endpoint_token}`;
}

function renderOverview() {
  $("#metric-endpoints").textContent = state.endpoints.length;
  $("#metric-channels").textContent = state.channels.length;
  $("#metric-events").textContent = state.events.length;
  $("#metric-deliveries").textContent = state.deliveries.length;

  $("#overview-events").innerHTML = state.events.slice(0, 5).map((event) => `
    <div class="compact-item">
      <div>
        <strong>${escapeHtml(event.type)}</strong>
        <span>${escapeHtml(new Date(event.received_at).toLocaleString())}</span>
      </div>
      ${statusBadge(event.status)}
    </div>
  `).join("") || `<div class="empty-state">Событий пока нет</div>`;

  $("#overview-endpoints").innerHTML = state.endpoints.slice(0, 5).map((endpoint) => `
    <div class="compact-item">
      <div>
        <strong>${escapeHtml(endpoint.name)}</strong>
        <span>${escapeHtml(short(endpointUrl(endpoint), 54))}</span>
      </div>
      ${statusBadge(endpoint.is_active ? "active" : "inactive")}
    </div>
  `).join("") || `<div class="empty-state">Endpoints пока не созданы</div>`;
}

function renderEndpoints() {
  const target = $("#endpoint-list");

  if (!state.endpoints.length) {
    target.innerHTML = `<div class="empty-state">Создай первый endpoint, чтобы получить URL приема webhook.</div>`;
    return;
  }

  target.innerHTML = `
    <table>
      <thead>
        <tr>
          <th>ID</th>
          <th>Название</th>
          <th>URL приема</th>
          <th>Secret</th>
          <th>Статус</th>
          <th>Действия</th>
        </tr>
      </thead>
      <tbody>
        ${state.endpoints.map((endpoint) => `
          <tr>
            <td>${endpoint.id}</td>
            <td>${escapeHtml(endpoint.name)}<br><span class="muted">${escapeHtml(endpoint.source_type)}</span></td>
            <td><code title="${escapeHtml(endpointUrl(endpoint))}">${escapeHtml(short(endpointUrl(endpoint), 48))}</code></td>
            <td><code title="${escapeHtml(endpoint.secret)}">${escapeHtml(short(endpoint.secret, 20))}</code></td>
            <td>${statusBadge(endpoint.is_active ? "active" : "inactive")}</td>
            <td>
              <div class="actions">
                <button data-copy="${escapeHtml(endpointUrl(endpoint))}" type="button">URL</button>
                <button data-copy="${escapeHtml(endpoint.secret)}" type="button">Secret</button>
                <button data-endpoint-toggle="${endpoint.id}" type="button">${endpoint.is_active ? "Отключить" : "Включить"}</button>
                <button class="danger-button" data-endpoint-delete="${endpoint.id}" type="button">Удалить</button>
              </div>
            </td>
          </tr>
        `).join("")}
      </tbody>
    </table>
  `;
}

function renderEndpointSelects() {
  const options = state.endpoints.map((endpoint) => `
    <option value="${endpoint.id}">${escapeHtml(endpoint.name)} · #${endpoint.id}</option>
  `).join("");
  const fallback = `<option value="">Нет endpoints</option>`;

  $("#rule-endpoint-select").innerHTML = options || fallback;
  $("#intake-endpoint-select").innerHTML = options || fallback;
  updateIntakeUrl();
}

function renderChannelFields() {
  const type = $("#channel-type").value;
  const target = $("#channel-config-fields");

  if (type === "slack") {
    target.innerHTML = `
      <label>
        <span>Incoming webhook URL</span>
        <input name="webhook_url" placeholder="https://hooks.slack.com/services/..." required>
      </label>
    `;
    return;
  }

  if (type === "email") {
    target.innerHTML = `
      <label>
        <span>Email получателя</span>
        <input name="to" type="email" placeholder="ops@example.com" required>
      </label>
      <label>
        <span>Тема письма</span>
        <input name="subject" value="Webhook notification">
      </label>
    `;
    return;
  }

  target.innerHTML = `
    <label>
      <span>URL отправки</span>
      <input name="url" placeholder="https://example.com/notify" required>
    </label>
    <label>
      <span>Secret для исходящей подписи</span>
      <input name="secret" placeholder="optional">
    </label>
  `;
}

function renderChannels() {
  const target = $("#channel-list");

  if (!state.channels.length) {
    target.innerHTML = `<div class="empty-state">Добавь Slack, email или outgoing webhook-канал для доставок.</div>`;
    return;
  }

  target.innerHTML = `
    <table>
      <thead>
        <tr>
          <th>ID</th>
          <th>Название</th>
          <th>Тип</th>
          <th>Config</th>
          <th>Статус</th>
          <th>Действия</th>
        </tr>
      </thead>
      <tbody>
        ${state.channels.map((channel) => `
          <tr>
            <td>${channel.id}</td>
            <td>${escapeHtml(channel.name)}</td>
            <td>${escapeHtml(channel.channel_type)}</td>
            <td><code title="${escapeHtml(pretty(channel.config))}">${escapeHtml(short(pretty(channel.config), 42))}</code></td>
            <td>${statusBadge(channel.is_active ? "active" : "inactive")}</td>
            <td>
              <div class="actions">
                <button data-channel-test="${channel.id}" type="button">Тест</button>
                <button data-channel-toggle="${channel.id}" type="button">${channel.is_active ? "Отключить" : "Включить"}</button>
                <button class="danger-button" data-channel-delete="${channel.id}" type="button">Удалить</button>
              </div>
            </td>
          </tr>
        `).join("")}
      </tbody>
    </table>
  `;
}

function renderRuleChannels() {
  const target = $("#rule-channel-checks");
  target.innerHTML = state.channels.map((channel) => `
    <label>
      <input type="checkbox" value="${channel.id}">
      <span>${escapeHtml(channel.name)} · ${escapeHtml(channel.channel_type)}</span>
    </label>
  `).join("") || `<div class="empty-state">Сначала создай канал уведомлений</div>`;
}

function renderRules() {
  const target = $("#rule-list");

  if (!state.rules.length) {
    target.innerHTML = `<div class="empty-state">Для выбранного endpoint правил пока нет.</div>`;
    return;
  }

  target.innerHTML = `
    <table>
      <thead>
        <tr>
          <th>ID</th>
          <th>Название</th>
          <th>Условие</th>
          <th>Каналы</th>
          <th>Статус</th>
          <th>Действия</th>
        </tr>
      </thead>
      <tbody>
        ${state.rules.map((rule) => `
          <tr>
            <td>${rule.id}</td>
            <td>${escapeHtml(rule.name)}</td>
            <td><code>${escapeHtml(rule.field)} ${escapeHtml(rule.operator)} ${escapeHtml(rule.value ?? "")}</code></td>
            <td>${escapeHtml(rule.notify_channel_ids.join(", "))}</td>
            <td>${statusBadge(rule.is_active ? "active" : "inactive")}</td>
            <td>
              <div class="actions">
                <button data-rule-toggle="${rule.id}" type="button">${rule.is_active ? "Отключить" : "Включить"}</button>
                <button class="danger-button" data-rule-delete="${rule.id}" type="button">Удалить</button>
              </div>
            </td>
          </tr>
        `).join("")}
      </tbody>
    </table>
  `;
}

function renderEvents() {
  const target = $("#event-list");

  if (!state.events.length) {
    target.innerHTML = `<div class="empty-state">Входящие события появятся после отправки webhook.</div>`;
    return;
  }

  target.innerHTML = `
    <table>
      <thead>
        <tr>
          <th>ID</th>
          <th>Endpoint</th>
          <th>Тип</th>
          <th>Статус</th>
          <th>Payload</th>
          <th>Получено</th>
        </tr>
      </thead>
      <tbody>
        ${state.events.map((event) => `
          <tr>
            <td>${event.id}</td>
            <td>${event.endpoint_id}</td>
            <td>${escapeHtml(event.type)}</td>
            <td>${statusBadge(event.status)}</td>
            <td><code title="${escapeHtml(pretty(event.payload))}">${escapeHtml(short(pretty(event.payload), 54))}</code></td>
            <td>${escapeHtml(new Date(event.received_at).toLocaleString())}</td>
          </tr>
        `).join("")}
      </tbody>
    </table>
  `;
  renderOverview();
}

function renderDeliveries() {
  const target = $("#delivery-list");

  if (!state.deliveries.length) {
    target.innerHTML = `<div class="empty-state">Доставки появятся после совпадения правила и отправки уведомления.</div>`;
    return;
  }

  target.innerHTML = `
    <table>
      <thead>
        <tr>
          <th>ID</th>
          <th>Event</th>
          <th>Channel</th>
          <th>Rule</th>
          <th>Статус</th>
          <th>Код</th>
          <th>Ошибка</th>
        </tr>
      </thead>
      <tbody>
        ${state.deliveries.map((delivery) => `
          <tr>
            <td>${delivery.id}</td>
            <td>${delivery.event_id}</td>
            <td>${delivery.notification_channel_id}</td>
            <td>${delivery.rule_id ?? "-"}</td>
            <td>${statusBadge(delivery.status)}</td>
            <td>${delivery.response_code ?? "-"}</td>
            <td>${escapeHtml(short(delivery.error_message || delivery.response_body || "-", 64))}</td>
          </tr>
        `).join("")}
      </tbody>
    </table>
  `;
  renderOverview();
}

async function copyText(value) {
  await navigator.clipboard.writeText(value);
  showToast("Скопировано");
}

function getEndpoint(id) {
  return state.endpoints.find((endpoint) => String(endpoint.id) === String(id));
}

function getChannel(id) {
  return state.channels.find((channel) => String(channel.id) === String(id));
}

function getRule(id) {
  return state.rules.find((rule) => String(rule.id) === String(id));
}

function updateIntakeUrl() {
  const endpoint = getEndpoint($("#intake-endpoint-select").value);
  $("#intake-url").textContent = endpoint ? endpointUrl(endpoint) : "-";
}

async function sha256HmacHex(secret, message) {
  const encoder = new TextEncoder();
  const key = await crypto.subtle.importKey(
    "raw",
    encoder.encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"],
  );
  const signature = await crypto.subtle.sign("HMAC", key, encoder.encode(message));
  return Array.from(new Uint8Array(signature))
    .map((byte) => byte.toString(16).padStart(2, "0"))
    .join("");
}

async function submitIntake(event) {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  const endpoint = getEndpoint(form.get("endpoint_id"));

  if (!endpoint) {
    showToast("Выбери endpoint", "error");
    return;
  }

  const payloadText = String(form.get("payload"));
  JSON.parse(payloadText);

  const signature = await sha256HmacHex(endpoint.secret, payloadText);
  $("#intake-signature").textContent = `sha256=${signature}`;

  const response = await fetch(endpointUrl(endpoint), {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-Signature": `sha256=${signature}`,
      "X-Event-Type": String(form.get("event_type")),
    },
    body: payloadText,
  });

  const result = await parseResponse(response);
  $("#intake-result").textContent = pretty(result);
  showToast("Webhook принят");
  await Promise.all([loadEvents(), loadDeliveries()]);
}

function channelConfigFromForm(type, form) {
  if (type === "slack") {
    return { webhook_url: form.get("webhook_url") };
  }
  if (type === "email") {
    return { to: form.get("to"), subject: form.get("subject") };
  }
  return { url: form.get("url"), secret: form.get("secret") || undefined };
}

function bindEvents() {
  $$("[data-auth-tab]").forEach((button) => {
    button.addEventListener("click", () => setAuthMode(button.dataset.authTab));
  });

  $("#login-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    try {
      await login(form.get("username"), form.get("password"));
      showToast("Вход выполнен");
    } catch (error) {
      showToast(error.message, "error");
    }
  });

  $("#register-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    try {
      await registerUser({
        username: form.get("username"),
        email: form.get("email"),
        password: form.get("password"),
      });
      formElement.reset();
    } catch (error) {
      showToast(error.message, "error");
    }
  });

  $$(".nav-item").forEach((button) => {
    button.addEventListener("click", () => switchSection(button.dataset.section));
  });

  $$("[data-section-link]").forEach((button) => {
    button.addEventListener("click", () => switchSection(button.dataset.sectionLink));
  });

  $("#logout-button").addEventListener("click", () => {
    localStorage.removeItem("wm_token");
    state.token = null;
    showApp(false);
  });

  $("#refresh-all").addEventListener("click", () => {
    loadAll().then(() => showToast("Данные обновлены")).catch((error) => showToast(error.message, "error"));
  });

  $("#endpoint-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    try {
      await api(`${API_PREFIX}/endpoints`, {
        method: "POST",
        body: JSON.stringify({
          name: form.get("name"),
          source_type: form.get("source_type"),
          is_active: form.has("is_active"),
        }),
      });
      formElement.reset();
      formElement.elements.is_active.checked = true;
      await loadEndpoints();
      renderOverview();
      showToast("Endpoint создан");
    } catch (error) {
      showToast(error.message, "error");
    }
  });

  $("#channel-type").addEventListener("change", renderChannelFields);

  $("#channel-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    const channelType = form.get("channel_type");
    try {
      await api(`${API_PREFIX}/notification-channels`, {
        method: "POST",
        body: JSON.stringify({
          name: form.get("name"),
          channel_type: channelType,
          config: channelConfigFromForm(channelType, form),
          is_active: form.has("is_active"),
        }),
      });
      formElement.reset();
      renderChannelFields();
      await loadChannels();
      renderOverview();
      showToast("Канал создан");
    } catch (error) {
      showToast(error.message, "error");
    }
  });

  $("#rule-endpoint-select").addEventListener("change", () => {
    loadRules().catch((error) => showToast(error.message, "error"));
  });

  $("#rule-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    const endpointId = form.get("endpoint_id");
    const channelIds = $$("#rule-channel-checks input:checked").map((input) => Number(input.value));

    if (!endpointId || !channelIds.length) {
      showToast("Выбери endpoint и минимум один канал", "error");
      return;
    }

    try {
      await api(`${API_PREFIX}/endpoints/${endpointId}/rules`, {
        method: "POST",
        body: JSON.stringify({
          name: form.get("name"),
          field: form.get("field"),
          operator: form.get("operator"),
          value: form.get("value") || null,
          notify_channel_ids: channelIds,
          message_template: form.get("message_template"),
          is_active: true,
        }),
      });
      formElement.reset();
      renderRuleChannels();
      renderEndpointSelects();
      await loadRules();
      showToast("Правило создано");
    } catch (error) {
      showToast(error.message, "error");
    }
  });

  $("#intake-endpoint-select").addEventListener("change", updateIntakeUrl);

  $("#intake-form").addEventListener("submit", (event) => {
    submitIntake(event).catch((error) => showToast(error.message, "error"));
  });

  $("#reload-endpoints").addEventListener("click", () => loadEndpoints().then(renderOverview));
  $("#reload-channels").addEventListener("click", () => loadChannels().then(renderOverview));
  $("#reload-rules").addEventListener("click", () => loadRules());
  $("#reload-events").addEventListener("click", () => loadEvents());
  $("#reload-deliveries").addEventListener("click", () => loadDeliveries());

  document.addEventListener("click", async (event) => {
    const button = event.target.closest("button");
    if (!button) return;

    try {
      if (button.dataset.copy) {
        await copyText(button.dataset.copy);
      }

      if (button.dataset.endpointDelete) {
        await api(`${API_PREFIX}/endpoints/${button.dataset.endpointDelete}`, { method: "DELETE" });
        await loadAll();
        showToast("Endpoint удален");
      }

      if (button.dataset.endpointToggle) {
        const endpoint = getEndpoint(button.dataset.endpointToggle);
        await api(`${API_PREFIX}/endpoints/${endpoint.id}`, {
          method: "PUT",
          body: JSON.stringify({ is_active: !endpoint.is_active }),
        });
        await loadEndpoints();
        renderOverview();
      }

      if (button.dataset.channelDelete) {
        await api(`${API_PREFIX}/notification-channels/${button.dataset.channelDelete}`, { method: "DELETE" });
        await loadAll();
        showToast("Канал удален");
      }

      if (button.dataset.channelToggle) {
        const channel = getChannel(button.dataset.channelToggle);
        await api(`${API_PREFIX}/notification-channels/${channel.id}`, {
          method: "PUT",
          body: JSON.stringify({ is_active: !channel.is_active }),
        });
        await loadChannels();
        renderOverview();
      }

      if (button.dataset.channelTest) {
        const result = await api(`${API_PREFIX}/notification-channels/${button.dataset.channelTest}/test`, {
          method: "POST",
          body: JSON.stringify({ message: "Webhook Manager test notification" }),
        });
        showToast(result.status === "success" ? "Тест отправлен" : result.error_message || "Тест завершился ошибкой", result.status === "success" ? "success" : "error");
      }

      if (button.dataset.ruleDelete) {
        await api(`${API_PREFIX}/rules/${button.dataset.ruleDelete}`, { method: "DELETE" });
        await loadRules();
        showToast("Правило удалено");
      }

      if (button.dataset.ruleToggle) {
        const rule = getRule(button.dataset.ruleToggle);
        await api(`${API_PREFIX}/rules/${rule.id}`, {
          method: "PUT",
          body: JSON.stringify({ is_active: !rule.is_active }),
        });
        await loadRules();
      }
    } catch (error) {
      showToast(error.message, "error");
    }
  });
}

renderChannelFields();
bindEvents();

if (state.token) {
  bootstrap();
} else {
  showApp(false);
}
