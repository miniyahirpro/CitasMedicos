const API_PREFIX = "/api";
const TOKEN_KEY = "citas_token";

function out(targetId, payload) {
  const target = document.getElementById(targetId);
  if (!target) return;
  if (typeof payload === "string") {
    target.textContent = payload;
    return;
  }
  target.textContent = JSON.stringify(payload, null, 2);
}

function token() {
  return localStorage.getItem(TOKEN_KEY);
}

function setToken(value) {
  localStorage.setItem(TOKEN_KEY, value);
}

function clearSession() {
  localStorage.removeItem(TOKEN_KEY);
}

async function api(path, { method = "GET", body = null, auth = true, form = false } = {}) {
  const headers = {};
  if (auth) {
    const accessToken = token();
    if (!accessToken) throw new Error("Sesion no iniciada");
    headers.Authorization = `Bearer ${accessToken}`;
  }
  let payload = null;
  if (body && form) {
    headers["Content-Type"] = "application/x-www-form-urlencoded";
    payload = new URLSearchParams(body);
  } else if (body) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }
  const response = await fetch(`${API_PREFIX}${path}`, { method, headers, body: payload });
  const raw = await response.text();
  let data = raw;
  try {
    data = raw ? JSON.parse(raw) : null;
  } catch (_) {
    data = raw;
  }
  if (!response.ok) {
    const detail = data?.detail || raw || "Error de API";
    throw new Error(`${response.status} - ${detail}`);
  }
  return data;
}

async function getMe() {
  return api("/auth/me");
}

function initLoginPage() {
  const loginForm = document.getElementById("login-form");
  const registerForm = document.getElementById("register-form");

  loginForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const username = document.getElementById("login-username").value.trim();
    const password = document.getElementById("login-password").value;
    try {
      const data = await api("/auth/login", {
        method: "POST",
        form: true,
        auth: false,
        body: { username, password },
      });
      setToken(data.access_token);
      out("login-output", { login: "ok", expires_at: data.expires_at });
      window.location.href = "/dashboard";
    } catch (error) {
      out("login-output", `Error login: ${error.message}`);
    }
  });

  registerForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const payload = {
      username: document.getElementById("reg-username").value.trim(),
      password: document.getElementById("reg-password").value,
      full_name: document.getElementById("reg-full-name").value.trim(),
      address: document.getElementById("reg-address").value.trim(),
      email: document.getElementById("reg-email").value.trim(),
      phone: document.getElementById("reg-phone").value.trim(),
      age: Number(document.getElementById("reg-age").value),
      sex: document.getElementById("reg-sex").value,
    };
    try {
      const data = await api("/auth/register-patient", {
        method: "POST",
        auth: false,
        body: payload,
      });
      out("login-output", { registro: "ok", paciente: data });
    } catch (error) {
      out("login-output", `Error registro: ${error.message}`);
    }
  });
}

function validateSessionOrRedirect() {
  if (!token()) {
    window.location.href = "/";
    throw new Error("Sin sesion");
  }
}

function readNonEmpty(inputId) {
  const value = document.getElementById(inputId).value.trim();
  return value.length ? value : null;
}

async function initDashboardPage() {
  validateSessionOrRedirect();
  let currentUser;
  try {
    currentUser = await getMe();
    const meta = document.getElementById("user-meta");
    meta.textContent = `Usuario: ${currentUser.username} | Rol: ${currentUser.role} | ID: ${currentUser.id}`;
    out("dashboard-output", { session: "ok", user: currentUser });
  } catch (error) {
    clearSession();
    out("dashboard-output", `Sesion invalida: ${error.message}`);
    window.location.href = "/";
    return;
  }

  document.getElementById("logout-btn")?.addEventListener("click", () => {
    clearSession();
    window.location.href = "/";
  });

  document.getElementById("reload-user-btn")?.addEventListener("click", async () => {
    try {
      const me = await getMe();
      out("dashboard-output", { session: "refrescada", user: me });
    } catch (error) {
      out("dashboard-output", `Error al recargar: ${error.message}`);
    }
  });

  document.getElementById("load-notifications-btn")?.addEventListener("click", async () => {
    try {
      out("dashboard-output", await api("/notifications/"));
    } catch (error) {
      out("dashboard-output", `Error notificaciones: ${error.message}`);
    }
  });

  document.getElementById("mark-notification-read-btn")?.addEventListener("click", async () => {
    const id = readNonEmpty("notification-id-read");
    if (!id) {
      out("dashboard-output", "Especifica un ID de notificacion");
      return;
    }
    try {
      out("dashboard-output", await api(`/notifications/${id}/read`, { method: "PATCH" }));
    } catch (error) {
      out("dashboard-output", `Error actualizando notificacion: ${error.message}`);
    }
  });

  document.getElementById("appointment-create-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const payload = {
      appointment_date: document.getElementById("appt-date").value,
      appointment_time: document.getElementById("appt-time").value,
      reason: readNonEmpty("appt-reason"),
      patient_id: readNonEmpty("appt-patient-id"),
    };
    if (!payload.patient_id) delete payload.patient_id;
    try {
      out("dashboard-output", await api("/appointments/", { method: "POST", body: payload }));
    } catch (error) {
      out("dashboard-output", `Error creando cita: ${error.message}`);
    }
  });

  document.getElementById("load-appointments-btn")?.addEventListener("click", async () => {
    try {
      const path = currentUser.role === "doctor" ? "/appointments/" : "/appointments/mine";
      out("dashboard-output", await api(path));
    } catch (error) {
      out("dashboard-output", `Error consultando citas: ${error.message}`);
    }
  });

  document.getElementById("update-appointment-btn")?.addEventListener("click", async () => {
    const id = prompt("ID de cita a editar:");
    if (!id) return;
    const appointment_date = prompt("Nueva fecha YYYY-MM-DD (deja vacio para no cambiar):") || null;
    const appointment_time = prompt("Nueva hora HH:MM (deja vacio para no cambiar):") || null;
    const reason = prompt("Nuevo motivo (deja vacio para no cambiar):") || null;
    const status = prompt("Nuevo estado scheduled/cancelled/completed (deja vacio para no cambiar):") || null;
    const payload = {};
    if (appointment_date) payload.appointment_date = appointment_date;
    if (appointment_time) payload.appointment_time = appointment_time;
    if (reason) payload.reason = reason;
    if (status) payload.status = status;
    try {
      out("dashboard-output", await api(`/appointments/${id}`, { method: "PUT", body: payload }));
    } catch (error) {
      out("dashboard-output", `Error editando cita: ${error.message}`);
    }
  });

  document.getElementById("delete-appointment-btn")?.addEventListener("click", async () => {
    const id = prompt("ID de cita a eliminar:");
    if (!id) return;
    try {
      await api(`/appointments/${id}`, { method: "DELETE" });
      out("dashboard-output", { deleted: id });
    } catch (error) {
      out("dashboard-output", `Error eliminando cita: ${error.message}`);
    }
  });

  document.getElementById("load-patients-btn")?.addEventListener("click", async () => {
    try {
      out("dashboard-output", await api("/patients/"));
    } catch (error) {
      out("dashboard-output", `Error listando pacientes: ${error.message}`);
    }
  });

  document.getElementById("get-patient-btn")?.addEventListener("click", async () => {
    let id = readNonEmpty("patient-id-input");
    if (!id && currentUser.role === "patient") id = currentUser.id;
    if (!id) {
      out("dashboard-output", "Especifica ID paciente");
      return;
    }
    try {
      out("dashboard-output", await api(`/patients/${id}`));
    } catch (error) {
      out("dashboard-output", `Error consultando paciente: ${error.message}`);
    }
  });

  document.getElementById("update-patient-btn")?.addEventListener("click", async () => {
    const id = prompt("ID de paciente a editar:");
    if (!id) return;
    const payload = {};
    const full_name = prompt("Nombre completo (vacio = sin cambio):");
    const address = prompt("Direccion (vacio = sin cambio):");
    const email = prompt("Correo (vacio = sin cambio):");
    const phone = prompt("Telefono (vacio = sin cambio):");
    const age = prompt("Edad (vacio = sin cambio):");
    const sex = prompt("Sexo male/female/other (vacio = sin cambio):");
    const password = prompt("Nueva contrasena (vacio = sin cambio):");
    if (full_name) payload.full_name = full_name;
    if (address) payload.address = address;
    if (email) payload.email = email;
    if (phone) payload.phone = phone;
    if (age) payload.age = Number(age);
    if (sex) payload.sex = sex;
    if (password) payload.password = password;
    try {
      out("dashboard-output", await api(`/patients/${id}`, { method: "PUT", body: payload }));
    } catch (error) {
      out("dashboard-output", `Error editando paciente: ${error.message}`);
    }
  });

  document.getElementById("delete-patient-btn")?.addEventListener("click", async () => {
    const id = prompt("ID de paciente a eliminar:");
    if (!id) return;
    try {
      await api(`/patients/${id}`, { method: "DELETE" });
      out("dashboard-output", { deleted: id });
    } catch (error) {
      out("dashboard-output", `Error eliminando paciente: ${error.message}`);
    }
  });

  document.getElementById("clinical-create-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const payload = {
      patient_id: document.getElementById("clinical-patient-id").value.trim(),
      appointment_id: readNonEmpty("clinical-appointment-id"),
      temperature_c: Number(document.getElementById("clinical-temp").value),
      weight_kg: Number(document.getElementById("clinical-weight").value),
      height_cm: Number(document.getElementById("clinical-height").value),
      blood_pressure: document.getElementById("clinical-pressure").value.trim(),
      diagnosis: document.getElementById("clinical-diagnosis").value.trim(),
      lab_results: readNonEmpty("clinical-labs"),
      prescriptions: readNonEmpty("clinical-prescriptions"),
      notes: readNonEmpty("clinical-notes"),
    };
    if (!payload.appointment_id) delete payload.appointment_id;
    try {
      out("dashboard-output", await api("/clinical-records/", { method: "POST", body: payload }));
    } catch (error) {
      out("dashboard-output", `Error creando historia clinica: ${error.message}`);
    }
  });

  document.getElementById("get-history-btn")?.addEventListener("click", async () => {
    let patientId = readNonEmpty("history-patient-id");
    if (!patientId && currentUser.role === "patient") patientId = currentUser.id;
    if (!patientId) {
      out("dashboard-output", "Proporciona un paciente para el historial");
      return;
    }
    try {
      out("dashboard-output", await api(`/clinical-records/${patientId}`));
    } catch (error) {
      out("dashboard-output", `Error consultando historial: ${error.message}`);
    }
  });

  document.getElementById("report-patients-btn")?.addEventListener("click", async () => {
    try {
      out("dashboard-output", await api("/reports/patients"));
    } catch (error) {
      out("dashboard-output", `Error reporte pacientes: ${error.message}`);
    }
  });

  document.getElementById("report-calendar-btn")?.addEventListener("click", async () => {
    try {
      const dateFilter = readNonEmpty("report-date");
      const path = dateFilter ? `/reports/calendar?report_date=${dateFilter}` : "/reports/calendar";
      out("dashboard-output", await api(path));
    } catch (error) {
      out("dashboard-output", `Error reporte calendario: ${error.message}`);
    }
  });

  document.getElementById("report-history-btn")?.addEventListener("click", async () => {
    const patientId = readNonEmpty("report-history-patient-id");
    if (!patientId) {
      out("dashboard-output", "Ingresa ID de paciente para el reporte de historial");
      return;
    }
    try {
      out("dashboard-output", await api(`/reports/clinical-history/${patientId}`));
    } catch (error) {
      out("dashboard-output", `Error reporte historial: ${error.message}`);
    }
  });
}

const page = document.body.dataset.page;
if (page === "login") {
  initLoginPage();
}
if (page === "dashboard") {
  initDashboardPage();
}
