const statusDot = document.querySelector("#status-dot");
const connectionLabel = document.querySelector("#connection-label");
const connection = document.querySelector(".connection");
const speed = document.querySelector("#speed");
const speedValue = document.querySelector("#speed-value");
const events = document.querySelector("#events");
const diagnosticPill = document.querySelector("#diagnostic-pill");
const reconnect = document.querySelector("#reconnect");
const estop = document.querySelector("#estop");
const padButtons = Array.from(document.querySelectorAll("[data-linear][data-angular]"));

const fields = {
  x: document.querySelector("#odom-x"),
  y: document.querySelector("#odom-y"),
  yaw: document.querySelector("#odom-yaw"),
  linear: document.querySelector("#linear"),
  angular: document.querySelector("#angular"),
  battery: document.querySelector("#battery"),
};

let socket = null;
let activeButton = null;
let repeatTimer = null;

function connect() {
  if (socket && socket.readyState <= WebSocket.OPEN) {
    return;
  }

  const protocol = window.location.protocol === "https:" ? "wss" : "ws";
  socket = new WebSocket(`${protocol}://${window.location.host}/ws`);
  setConnection(false, "Connecting");

  socket.addEventListener("open", () => {
    setConnection(true, "Online");
    addEvent("ws", "connected");
  });

  socket.addEventListener("close", () => {
    setConnection(false, "Offline");
    stopRepeating();
    addEvent("ws", "closed");
  });

  socket.addEventListener("error", () => {
    setConnection(false, "Error");
    addEvent("ws", "error");
  });

  socket.addEventListener("message", (event) => {
    const message = JSON.parse(event.data);
    if (message.type === "state") {
      renderState(message.state);
    }
  });
}

function setConnection(online, label) {
  connection.dataset.status = online ? "online" : "offline";
  statusDot.setAttribute("aria-label", label);
  connectionLabel.textContent = label;
}

function renderState(state) {
  fields.x.textContent = `${formatNumber(state.odom.x)} m`;
  fields.y.textContent = `${formatNumber(state.odom.y)} m`;
  fields.yaw.textContent = `${formatNumber(state.odom.yaw)} rad`;
  fields.linear.textContent = `${formatNumber(state.odom.linear)} m/s`;
  fields.angular.textContent = `${formatNumber(state.odom.angular)} rad/s`;
  fields.battery.textContent = `${Math.round(state.battery.percentage * 100)}%`;
  diagnosticPill.textContent = state.diagnostics.message;
  diagnosticPill.dataset.level = String(state.diagnostics.level);
}

function formatNumber(value) {
  return Number(value || 0).toFixed(3);
}

function sendVelocity(linearScale, angularScale, source) {
  if (!socket || socket.readyState !== WebSocket.OPEN) {
    return;
  }

  const scale = Number(speed.value);
  const payload = {
    type: "cmd_vel",
    linear: linearScale * 0.6 * scale,
    angular: angularScale * 1.8 * scale,
    source,
  };
  socket.send(JSON.stringify(payload));
}

function sendEstop() {
  if (!socket || socket.readyState !== WebSocket.OPEN) {
    return;
  }
  socket.send(JSON.stringify({ type: "estop" }));
  addEvent("safety", "estop");
}

function beginRepeating(button) {
  activeButton = button;
  padButtons.forEach((item) => item.classList.toggle("active", item === button));
  const linear = Number(button.dataset.linear);
  const angular = Number(button.dataset.angular);
  sendVelocity(linear, angular, "web");
  repeatTimer = window.setInterval(() => sendVelocity(linear, angular, "web"), 100);
  addEvent("cmd", `${linear.toFixed(1)}, ${angular.toFixed(1)}`);
}

function stopRepeating() {
  if (repeatTimer) {
    window.clearInterval(repeatTimer);
  }
  repeatTimer = null;
  activeButton = null;
  padButtons.forEach((item) => item.classList.remove("active"));
  sendVelocity(0, 0, "release");
}

function addEvent(type, message) {
  const item = document.createElement("li");
  const now = new Date().toLocaleTimeString();
  item.innerHTML = `<strong>${type}</strong><span>${now} ${message}</span>`;
  events.prepend(item);
  while (events.children.length > 8) {
    events.lastElementChild.remove();
  }
}

speed.addEventListener("input", () => {
  speedValue.textContent = `${Math.round(Number(speed.value) * 100)}%`;
});

padButtons.forEach((button) => {
  button.addEventListener("pointerdown", () => beginRepeating(button));
  button.addEventListener("pointerup", stopRepeating);
  button.addEventListener("pointerleave", () => {
    if (activeButton === button) {
      stopRepeating();
    }
  });
});

estop.addEventListener("click", () => {
  stopRepeating();
  sendEstop();
});

reconnect.addEventListener("click", connect);

window.addEventListener("keydown", (event) => {
  if (activeButton || event.repeat) {
    return;
  }
  const keyMap = {
    ArrowUp: [1, 0],
    ArrowDown: [-1, 0],
    ArrowLeft: [0, 1],
    ArrowRight: [0, -1],
    " ": [0, 0],
  };
  if (!keyMap[event.key]) {
    return;
  }
  event.preventDefault();
  const [linear, angular] = keyMap[event.key];
  const button = padButtons.find(
    (item) => Number(item.dataset.linear) === linear && Number(item.dataset.angular) === angular,
  );
  if (button) {
    beginRepeating(button);
  }
});

window.addEventListener("keyup", (event) => {
  if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", " "].includes(event.key)) {
    stopRepeating();
  }
});

connect();
