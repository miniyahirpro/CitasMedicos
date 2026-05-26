const API_PREFIX = "/api";
const TOKEN_KEY = "citas_token";

function mapValidationMessage(item) {
  const code = item?.type || "";
  const ctx = item?.ctx || {};
  switch (code) {
    case "missing":
      return "Campo obligatorio";
    case "string_too_short":
      return `Debe tener al menos ${ctx.min_length} caracteres`;
    case "string_too_long":
      return `Debe tener como máximo ${ctx.max_length} caracteres`;
    case "greater_than_equal":
      return `Debe ser mayor o igual a ${ctx.ge}`;
    case "less_than_equal":
      return `Debe ser menor o igual a ${ctx.le}`;
    case "int_parsing":
      return "Debe ser un número entero";
    case "float_parsing":
      return "Debe ser un número válido";
    case "uuid_parsing":
    case "uuid_type":
      return "Debe tener formato UUID válido";
    case "literal_error":
      return "Valor no permitido";
    case "date_from_datetime_parsing":
    case "date_parsing":
      return "Formato de fecha inválido";
    case "time_parsing":
      return "Formato de hora inválido";
    default:
      return item?.msg || "Error de validación";
  }
}

function formatErrorDetail(detail) {
  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        const path = Array.isArray(item?.loc)
          ? item.loc.filter((part) => part !== "body").join(".")
          : "";
        const message = mapValidationMessage(item);
        return path ? `${path}: ${message}` : message;
      })
      .join(" | ");
  }
  if (typeof detail === "string") return detail;
  if (detail && typeof detail === "object") return JSON.stringify(detail);
  return "Error del API";
}

function showFormMessage(element, text, type = "success") {
  if (!element) return;
  element.textContent = text;
  element.hidden = false;
  element.className = `form-message ${type === "error" ? "is-error" : "is-success"}`;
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
    const detail = data?.detail ?? raw;
    throw new Error(`${response.status} - ${formatErrorDetail(detail)}`);
  }
  return data;
}

async function getMe() {
  return api("/auth/me");
}

function initLoginPage() {
  const loginForm = document.getElementById("login-form");
  const loginMessage = document.getElementById("login-message");
  const registerForm = document.getElementById("register-form");
  const registerMessage = document.getElementById("register-message");

  function showLoginMessage(text, type = "success") {
    showFormMessage(loginMessage, text, type);
  }

  function showRegisterMessage(text, type = "success") {
    showFormMessage(registerMessage, text, type);
  }

  loginForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (loginMessage) loginMessage.hidden = true;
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
      showLoginMessage("Inicio de sesion correcto. Redirigiendo...");
      window.location.href = "/dashboard";
    } catch (error) {
      showLoginMessage(`No se pudo iniciar sesion: ${error.message}`, "error");
    }
  });

  registerForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (registerMessage) {
      registerMessage.hidden = true;
    }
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
      const patientId = data?.id ? ` ID: ${data.id}.` : "";
      showRegisterMessage(`Paciente registrado correctamente.${patientId}`);
      registerForm.reset();
    } catch (error) {
      showRegisterMessage(`No se pudo registrar el paciente: ${error.message}`, "error");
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

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function textOrDash(value) {
  if (value === null || value === undefined || value === "") return "-";
  return String(value);
}

function humanizeAppointmentStatus(status) {
  const statuses = {
    scheduled: "Programada",
    completed: "Completada",
    cancelled: "Cancelada",
  };
  return statuses[status] || status;
}

function humanizeUserRole(role) {
  const roles = {
    doctor: "medico",
    patient: "paciente",
  };
  return roles[role] || role;
}

const appointmentsById = new Map();
const notificationsById = new Map();

function toAppointmentFolio(appointmentId) {
  return String(appointmentId || "")
    .split("-")[0]
    .toUpperCase();
}

function cacheAppointments(appointments) {
  appointmentsById.clear();
  for (const appointment of appointments) {
    if (appointment?.id) {
      appointmentsById.set(appointment.id, appointment);
    }
  }
}

function cacheNotifications(notifications) {
  notificationsById.clear();
  for (const notification of notifications) {
    if (notification?.id) {
      notificationsById.set(notification.id, notification);
    }
  }
}

function renderDashboardResults(html) {
  const target = document.getElementById("dashboard-results");
  if (!target) return;
  target.innerHTML = html;
}

function renderDashboardError(context, message) {
  renderDashboardResults(
    `<div class="result-error"><strong>${escapeHtml(context)}:</strong> ${escapeHtml(message)}</div>`
  );
}

function renderPatientsTable(patients, title) {
  if (!Array.isArray(patients) || patients.length === 0) {
    renderDashboardResults(
      `<div class="result-meta">${escapeHtml(title)}</div><p class="result-empty">No hay pacientes para mostrar.</p>`
    );
    return;
  }
  const rows = patients
    .map(
      (patient) => `
        <tr>
          <td>${escapeHtml(patient.full_name)}</td>
          <td>${escapeHtml(patient.username)}</td>
          <td>${escapeHtml(patient.email)}</td>
          <td>${escapeHtml(patient.phone)}</td>
          <td>${escapeHtml(patient.age)}</td>
          <td>${escapeHtml(patient.sex)}</td>
        </tr>`
    )
    .join("");
  renderDashboardResults(`
    <div class="result-meta">${escapeHtml(title)} (${patients.length})</div>
    <div class="result-table-wrap">
      <table class="result-table">
        <thead>
          <tr>
            <th>Nombre</th>
            <th>Usuario</th>
            <th>Correo</th>
            <th>Telefono</th>
            <th>Edad</th>
            <th>Sexo</th>
          </tr>
        </thead>
        <tbody>${rows}</tbody>
      </table>
    </div>
  `);
}

function renderAppointmentsTable(source, title = "Citas") {
  const appointments = Array.isArray(source)
    ? source
    : Array.isArray(source?.appointments)
      ? source.appointments
      : [];
  cacheAppointments(appointments);
  const total = typeof source?.total === "number" ? source.total : appointments.length;
  const reportDate = source?.report_date ?? null;
  if (!appointments.length) {
    renderDashboardResults(
      `<div class="result-meta">${escapeHtml(title)}</div><p class="result-empty">No hay citas para mostrar.</p>`
    );
    return;
  }
  const rows = appointments
    .map(
      (appointment) => `
        <tr>
          <td><span class="result-pill">${escapeHtml(toAppointmentFolio(appointment.id))}</span></td>
          <td>${escapeHtml(appointment.appointment_date)}</td>
          <td>${escapeHtml(appointment.appointment_time)}</td>
          <td>${escapeHtml(appointment.patient_name)}</td>
          <td><span class="result-pill">${escapeHtml(humanizeAppointmentStatus(appointment.status))}</span></td>
          <td>${escapeHtml(textOrDash(appointment.reason))}</td>
          <td>
            <div class="table-actions">
              <button class="btn-mini btn-muted" type="button" data-appt-action="edit" data-appt-id="${escapeHtml(appointment.id)}">Editar</button>
              <button class="btn-mini btn-danger" type="button" data-appt-action="delete" data-appt-id="${escapeHtml(appointment.id)}">Eliminar</button>
            </div>
          </td>
        </tr>`
    )
    .join("");
  const dateLabel = reportDate ? `Fecha: ${reportDate}` : "";
  const metaSuffix = dateLabel ? `${dateLabel} - Total: ${total}` : `Total: ${total}`;
  renderDashboardResults(`
    <div class="result-meta">${escapeHtml(title)} (${escapeHtml(metaSuffix)})</div>
    <div class="result-table-wrap">
      <table class="result-table">
        <thead>
          <tr>
            <th>Folio</th>
            <th>Fecha</th>
            <th>Hora</th>
            <th>Paciente</th>
            <th>Estado</th>
            <th>Motivo</th>
            <th>Acciones</th>
          </tr>
        </thead>
        <tbody>${rows}</tbody>
      </table>
    </div>
  `);
}

function renderNotificationsTable(notifications, title = "Notificaciones") {
  if (!Array.isArray(notifications) || notifications.length === 0) {
    renderDashboardResults(
      `<div class="result-meta">${escapeHtml(title)}</div><p class="result-empty">No hay notificaciones para mostrar.</p>`
    );
    return;
  }

  cacheNotifications(notifications);
  const rows = notifications
    .map(
      (notification) => `
        <tr>
          <td>${escapeHtml(notification.created_at)}</td>
          <td>${escapeHtml(notification.title)}</td>
          <td>${escapeHtml(notification.message)}</td>
          <td><span class="result-pill">${notification.is_read ? "Leida" : "Pendiente"}</span></td>
          <td>
            ${
              notification.is_read
                ? '<span class="small">Sin acciones</span>'
                : `<button class="btn-mini btn-alt" type="button" data-notif-action="read" data-notif-id="${escapeHtml(notification.id)}">Marcar leida</button>`
            }
          </td>
        </tr>`
    )
    .join("");

  renderDashboardResults(`
    <div class="result-meta">${escapeHtml(title)} (${notifications.length})</div>
    <div class="result-table-wrap">
      <table class="result-table">
        <thead>
          <tr>
            <th>Fecha</th>
            <th>Titulo</th>
            <th>Mensaje</th>
            <th>Estado</th>
            <th>Acciones</th>
          </tr>
        </thead>
        <tbody>${rows}</tbody>
      </table>
    </div>
  `);
}

function renderClinicalEntries(entries, title, patientSummary = "") {
  if (!Array.isArray(entries) || !entries.length) {
    renderDashboardResults(
      `<div class="result-meta">${escapeHtml(title)}</div><p class="result-empty">No hay entradas clinicas para mostrar.</p>`
    );
    return;
  }
  const rows = entries
    .map(
      (entry) => `
        <tr>
          <td>${escapeHtml(entry.created_at)}</td>
          <td>${escapeHtml(entry.diagnosis)}</td>
          <td>${escapeHtml(textOrDash(entry.prescriptions))}</td>
          <td>${escapeHtml(textOrDash(entry.notes))}</td>
          <td>${escapeHtml(entry.temperature_c)} C / ${escapeHtml(entry.weight_kg)} kg / ${escapeHtml(entry.height_cm)} cm / ${escapeHtml(entry.blood_pressure)}</td>
        </tr>`
    )
    .join("");
  renderDashboardResults(`
    <div class="result-meta">${escapeHtml(title)} (${entries.length})${patientSummary ? ` - ${escapeHtml(patientSummary)}` : ""}</div>
    <div class="result-table-wrap">
      <table class="result-table">
        <thead>
          <tr>
            <th>Fecha Registro</th>
            <th>Diagnostico</th>
            <th>Prescripciones</th>
            <th>Notas</th>
            <th>Signos Vitales</th>
          </tr>
        </thead>
        <tbody>${rows}</tbody>
      </table>
    </div>
  `);
}

async function initDashboardPage() {
  validateSessionOrRedirect();
  const appointmentMessage = document.getElementById("appointment-message");
  const appointmentPatientUsernameGroup = document.getElementById("appt-patient-username-group");
  const appointmentPatientUsernameInput = document.getElementById("appt-patient-username");
  const appointmentEditor = document.getElementById("appointment-editor");
  const appointmentEditorFolio = document.getElementById("appointment-editor-folio");
  const editApptDate = document.getElementById("edit-appt-date");
  const editApptTime = document.getElementById("edit-appt-time");
  const editApptReason = document.getElementById("edit-appt-reason");
  const editApptStatus = document.getElementById("edit-appt-status");
  const saveApptEditBtn = document.getElementById("save-appt-edit-btn");
  const cancelApptEditBtn = document.getElementById("cancel-appt-edit-btn");
  const dashboardResults = document.getElementById("dashboard-results");
  const patientsCard = document.getElementById("patients-card");
  const clinicalCreateForm = document.getElementById("clinical-create-form");
  const historyInput = document.getElementById("history-patient-id");
  const historyButton = document.getElementById("get-history-btn");
  const reportsSection = document.getElementById("reports-section");
  const clinicalMessage = document.getElementById("clinical-message");
  const notificationMessage = document.getElementById("notification-message");
  let editingAppointmentId = null;
  let currentNotifications = [];

  function showAppointmentMessage(text, type = "success") {
    showFormMessage(appointmentMessage, text, type);
  }

  function showClinicalMessage(text, type = "success") {
    showFormMessage(clinicalMessage, text, type);
  }

  function showNotificationMessage(text, type = "success") {
    showFormMessage(notificationMessage, text, type);
  }

  function setCurrentNotifications(notifications) {
    currentNotifications = Array.isArray(notifications) ? notifications : [];
    cacheNotifications(currentNotifications);
  }

  function applyRoleVisibility(user) {
    const isDoctor = user.role === "doctor";

    if (patientsCard) {
      patientsCard.hidden = !isDoctor;
    }
    if (reportsSection) {
      reportsSection.hidden = !isDoctor;
    }
    if (clinicalCreateForm) {
      clinicalCreateForm.hidden = !isDoctor;
    }
    if (clinicalMessage && !isDoctor) {
      clinicalMessage.hidden = true;
    }
    if (appointmentPatientUsernameGroup) {
      appointmentPatientUsernameGroup.hidden = !isDoctor;
    }
    if (appointmentPatientUsernameInput) {
      appointmentPatientUsernameInput.required = isDoctor;
      if (!isDoctor) appointmentPatientUsernameInput.value = "";
    }

    if (historyInput) {
      historyInput.hidden = !isDoctor;
      historyInput.value = isDoctor ? "" : user.username;
    }
    if (historyButton) {
      historyButton.textContent = isDoctor ? "Ver Historial por Usuario" : "Ver Mi Historial";
    }
  }

  function closeAppointmentEditor() {
    editingAppointmentId = null;
    if (appointmentEditor) {
      appointmentEditor.hidden = true;
    }
    if (appointmentEditorFolio) appointmentEditorFolio.textContent = "-";
    if (editApptDate) editApptDate.value = "";
    if (editApptTime) editApptTime.value = "";
    if (editApptReason) editApptReason.value = "";
    if (editApptStatus) editApptStatus.value = "";
  }

  function openAppointmentEditor(appointment) {
    if (!appointment?.id) return;
    editingAppointmentId = appointment.id;
    if (appointmentEditorFolio) appointmentEditorFolio.textContent = toAppointmentFolio(appointment.id);
    if (editApptDate) editApptDate.value = appointment.appointment_date || "";
    if (editApptTime) editApptTime.value = String(appointment.appointment_time || "").slice(0, 5);
    if (editApptReason) editApptReason.value = appointment.reason || "";
    if (editApptStatus) editApptStatus.value = "";
    if (appointmentEditor) appointmentEditor.hidden = false;
    showAppointmentMessage(
      `Editando cita folio ${toAppointmentFolio(appointment.id)}. Cambia los campos y guarda.`,
      "success"
    );
  }

  let currentUser;
  try {
    currentUser = await getMe();
    const meta = document.getElementById("user-meta");
    meta.textContent = `Usuario: ${currentUser.username} | Rol: ${humanizeUserRole(currentUser.role)}`;
    applyRoleVisibility(currentUser);
  } catch (error) {
    clearSession();
    window.location.href = "/";
    return;
  }

  document.getElementById("logout-btn")?.addEventListener("click", () => {
    clearSession();
    window.location.href = "/";
  });

  async function refreshAppointmentsView() {
    const path = currentUser.role === "doctor" ? "/appointments/" : "/appointments/mine";
    const data = await api(path);
    renderAppointmentsTable(data, currentUser.role === "doctor" ? "Citas registradas" : "Mis citas");
    return data;
  }

  cancelApptEditBtn?.addEventListener("click", () => {
    closeAppointmentEditor();
    showAppointmentMessage("Edicion cancelada.", "error");
  });

  saveApptEditBtn?.addEventListener("click", async () => {
    if (!editingAppointmentId) {
      showAppointmentMessage("Primero selecciona una cita en la tabla.", "error");
      return;
    }
    const payload = {};
    const newDate = editApptDate?.value?.trim();
    const newTime = editApptTime?.value?.trim();
    const newReason = editApptReason?.value?.trim();
    const newStatus = editApptStatus?.value;

    if (newDate) payload.appointment_date = newDate;
    if (newTime) payload.appointment_time = newTime;
    if (newReason) payload.reason = newReason;
    if (newStatus) payload.status = newStatus;

    if (Object.keys(payload).length === 0) {
      showAppointmentMessage("No hay cambios para guardar.", "error");
      return;
    }

    try {
      const updated = await api(`/appointments/${editingAppointmentId}`, { method: "PUT", body: payload });
      await refreshAppointmentsView();
      showAppointmentMessage(
        `Cita folio ${toAppointmentFolio(updated.id)} actualizada correctamente.`,
        "success"
      );
      closeAppointmentEditor();
    } catch (error) {
      showAppointmentMessage(`No se pudo editar la cita: ${error.message}`, "error");
      renderDashboardError("Edicion de cita", error.message);
    }
  });

  dashboardResults?.addEventListener("click", async (event) => {
    const appointmentButton = event.target.closest("button[data-appt-action]");
    if (appointmentButton) {
      const appointmentId = appointmentButton.dataset.apptId;
      const action = appointmentButton.dataset.apptAction;
      if (!appointmentId || !action) return;

      const appointment = appointmentsById.get(appointmentId);
      if (!appointment) {
        showAppointmentMessage("La cita seleccionada ya no esta disponible. Vuelve a consultar.", "error");
        return;
      }

      if (action === "edit") {
        openAppointmentEditor(appointment);
        return;
      }

      if (action === "delete") {
        const folio = toAppointmentFolio(appointmentId);
        const confirmed = confirm(`Eliminar cita folio ${folio}?`);
        if (!confirmed) {
          showAppointmentMessage("Eliminacion cancelada.", "error");
          return;
        }
        try {
          await api(`/appointments/${appointmentId}`, { method: "DELETE" });
          await refreshAppointmentsView();
          showAppointmentMessage(`Cita folio ${folio} eliminada correctamente.`, "success");
          if (editingAppointmentId === appointmentId) {
            closeAppointmentEditor();
          }
        } catch (error) {
          showAppointmentMessage(`No se pudo eliminar la cita: ${error.message}`, "error");
          renderDashboardError("Eliminacion de cita", error.message);
        }
      }
      return;
    }

    const notificationButton = event.target.closest("button[data-notif-action]");
    if (!notificationButton) return;
    const notificationId = notificationButton.dataset.notifId;
    const action = notificationButton.dataset.notifAction;
    if (!notificationId || action !== "read") return;

    const selectedNotification = notificationsById.get(notificationId);
    if (!selectedNotification) {
      showNotificationMessage("La notificacion ya no esta disponible. Vuelve a cargar la lista.", "error");
      return;
    }

    if (selectedNotification.is_read) {
      showNotificationMessage("La notificacion ya estaba marcada como leida.");
      return;
    }

    try {
      const updatedNotification = await api(`/notifications/${notificationId}/read`, { method: "PATCH" });
      setCurrentNotifications(
        currentNotifications.map((notification) =>
          notification.id === updatedNotification.id ? updatedNotification : notification
        )
      );
      renderNotificationsTable(currentNotifications);
      showNotificationMessage("Notificacion marcada como leida.");
    } catch (error) {
      showNotificationMessage(`No se pudo actualizar la notificacion: ${error.message}`, "error");
      renderDashboardError("Notificaciones", error.message);
    }
  });

  document.getElementById("load-notifications-btn")?.addEventListener("click", async () => {
    if (notificationMessage) notificationMessage.hidden = true;
    try {
      const notifications = await api("/notifications/");
      setCurrentNotifications(notifications);
      renderNotificationsTable(currentNotifications);
      showNotificationMessage(`Consulta completada. ${currentNotifications.length} notificacion(es).`);
    } catch (error) {
      showNotificationMessage(`No se pudieron cargar las notificaciones: ${error.message}`, "error");
      renderDashboardError("Notificaciones", error.message);
    }
  });

  document.getElementById("appointment-create-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (appointmentMessage) {
      appointmentMessage.hidden = true;
    }
    let patientId = null;
    let patientUsername = null;
    if (currentUser.role === "doctor") {
      patientUsername = readNonEmpty("appt-patient-username");
      if (!patientUsername) {
        showAppointmentMessage("Ingresa usuario de paciente para registrar la cita.", "error");
        renderDashboardError("Registro de cita", "Ingresa usuario de paciente");
        return;
      }
      try {
        const patient = await api(`/patients/by-username/${encodeURIComponent(patientUsername)}`);
        patientId = patient.user_id;
      } catch (error) {
        showAppointmentMessage(`No se encontro paciente '${patientUsername}'.`, "error");
        renderDashboardError("Registro de cita", `No se encontro paciente '${patientUsername}': ${error.message}`);
        return;
      }
    }
    const payload = {
      appointment_date: document.getElementById("appt-date").value,
      appointment_time: document.getElementById("appt-time").value,
      reason: readNonEmpty("appt-reason"),
      patient_id: patientId,
    };
    if (!payload.patient_id) delete payload.patient_id;
    try {
      const data = await api("/appointments/", { method: "POST", body: payload });
      const target = patientUsername ? ` para ${patientUsername}` : "";
      showAppointmentMessage(
        `Cita registrada correctamente${target}: ${data.appointment_date} ${data.appointment_time}.`
      );
      renderAppointmentsTable([data], "Cita registrada");
    } catch (error) {
      showAppointmentMessage(`No se pudo registrar la cita: ${error.message}`, "error");
      renderDashboardError("Registro de cita", error.message);
    }
  });

  document.getElementById("load-appointments-btn")?.addEventListener("click", async () => {
    if (appointmentMessage) {
      appointmentMessage.hidden = true;
    }
    try {
      const data = await refreshAppointmentsView();
      const count = Array.isArray(data)
        ? data.length
        : Array.isArray(data?.appointments)
          ? data.appointments.length
          : 0;
      showAppointmentMessage(`Consulta completada. ${count} cita(s) encontrada(s).`);
    } catch (error) {
      showAppointmentMessage(`No se pudieron consultar las citas: ${error.message}`, "error");
      renderDashboardError("Consulta de citas", error.message);
    }
  });

  document.getElementById("update-appointment-btn")?.addEventListener("click", async () => {
    try {
      if (appointmentsById.size === 0) {
        await refreshAppointmentsView();
      }
      showAppointmentMessage("Selecciona 'Editar' en la tabla de resultados para modificar una cita.");
      dashboardResults?.scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (error) {
      showAppointmentMessage(`No se pudieron cargar citas para editar: ${error.message}`, "error");
      renderDashboardError("Edicion de cita", error.message);
    }
  });

  document.getElementById("delete-appointment-btn")?.addEventListener("click", async () => {
    try {
      if (appointmentsById.size === 0) {
        await refreshAppointmentsView();
      }
      showAppointmentMessage("Selecciona 'Eliminar' en la tabla de resultados para borrar una cita.", "error");
      dashboardResults?.scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (error) {
      showAppointmentMessage(`No se pudieron cargar citas para eliminar: ${error.message}`, "error");
      renderDashboardError("Eliminacion de cita", error.message);
    }
  });

  document.getElementById("load-patients-btn")?.addEventListener("click", async () => {
    try {
      const data = await api("/patients/");
      renderPatientsTable(data, "Lista de pacientes");
    } catch (error) {
      renderDashboardError("Lista de pacientes", error.message);
    }
  });

  document.getElementById("get-patient-btn")?.addEventListener("click", async () => {
    let username = readNonEmpty("patient-id-input");
    if (!username && currentUser.role === "patient") username = currentUser.username;
    if (!username) {
      renderDashboardError("Consulta de paciente", "Especifica usuario de paciente");
      return;
    }
    try {
      const data = await api(`/patients/by-username/${encodeURIComponent(username)}`);
      renderPatientsTable([data], `Paciente consultado: ${username}`);
    } catch (error) {
      renderDashboardError("Consulta de paciente", error.message);
    }
  });

  document.getElementById("update-patient-btn")?.addEventListener("click", async () => {
    const username = prompt("Usuario del paciente a editar:");
    if (!username) return;

    let patient;
    try {
      patient = await api(`/patients/by-username/${encodeURIComponent(username.trim())}`);
    } catch (error) {
      renderDashboardError("Edicion de paciente", `No se encontro el usuario '${username}': ${error.message}`);
      return;
    }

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
    if (Object.keys(payload).length === 0) {
      renderDashboardError("Edicion de paciente", "No hay cambios para guardar.");
      return;
    }
    try {
      const updatedPatient = await api(`/patients/${patient.user_id}`, { method: "PUT", body: payload });
      renderPatientsTable([updatedPatient], "Paciente actualizado");
    } catch (error) {
      renderDashboardError("Edicion de paciente", error.message);
    }
  });

  document.getElementById("delete-patient-btn")?.addEventListener("click", async () => {
    const username = prompt("Usuario del paciente a eliminar:");
    if (!username) return;

    let patient;
    try {
      patient = await api(`/patients/by-username/${encodeURIComponent(username.trim())}`);
    } catch (error) {
      renderDashboardError("Eliminacion de paciente", `No se encontro el usuario '${username}': ${error.message}`);
      return;
    }

    try {
      await api(`/patients/${patient.user_id}`, { method: "DELETE" });
      renderDashboardResults(
        `<div class="result-meta">Paciente eliminado</div><p class="result-empty">Se elimino el paciente '${escapeHtml(username.trim())}'.</p>`
      );
    } catch (error) {
      renderDashboardError("Eliminacion de paciente", error.message);
    }
  });

  document.getElementById("clinical-create-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (clinicalMessage) {
      clinicalMessage.hidden = true;
    }
    const patientUsername = readNonEmpty("clinical-patient-username");
    if (!patientUsername) {
      showClinicalMessage("Ingresa usuario de paciente", "error");
      renderDashboardError("Registro historia clinica", "Ingresa usuario de paciente");
      return;
    }
    let patientId;
    try {
      const patient = await api(`/patients/by-username/${encodeURIComponent(patientUsername)}`);
      patientId = patient.user_id;
    } catch (error) {
      showClinicalMessage(`No se encontro paciente '${patientUsername}'`, "error");
      renderDashboardError("Registro historia clinica", error.message);
      return;
    }
    const payload = {
      patient_id: patientId,
      temperature_c: Number(document.getElementById("clinical-temp").value),
      weight_kg: Number(document.getElementById("clinical-weight").value),
      height_cm: Number(document.getElementById("clinical-height").value),
      blood_pressure: document.getElementById("clinical-pressure").value.trim(),
      diagnosis: document.getElementById("clinical-diagnosis").value.trim(),
      lab_results: readNonEmpty("clinical-labs"),
      prescriptions: readNonEmpty("clinical-prescriptions"),
      notes: readNonEmpty("clinical-notes"),
    };
    try {
      const data = await api("/clinical-records/", { method: "POST", body: payload });
      showClinicalMessage("Historia clinica registrada correctamente.");
      renderClinicalEntries([data], "Registro clinico creado", `Paciente: ${patientUsername}`);
    } catch (error) {
      showClinicalMessage(`No se pudo registrar la historia clinica: ${error.message}`, "error");
      renderDashboardError("Registro historia clinica", error.message);
    }
  });

  document.getElementById("get-history-btn")?.addEventListener("click", async () => {
    let username = readNonEmpty("history-patient-id");
    if (!username && currentUser.role === "patient") username = currentUser.username;
    if (!username) {
      renderDashboardError("Historial clinico", "Proporciona usuario de paciente para el historial");
      return;
    }
    try {
      const data = await api(`/clinical-records/by-username/${encodeURIComponent(username)}`);
      renderClinicalEntries(data, "Historial clinico", `Paciente: ${username}`);
    } catch (error) {
      renderDashboardError("Historial clinico", error.message);
    }
  });

  document.getElementById("report-patients-btn")?.addEventListener("click", async () => {
    try {
      const data = await api("/reports/patients");
      renderPatientsTable(data.patients, `Reporte de pacientes (total: ${data.total})`);
    } catch (error) {
      renderDashboardError("Reporte pacientes", error.message);
    }
  });

  document.getElementById("report-calendar-btn")?.addEventListener("click", async () => {
    try {
      const dateFilter = readNonEmpty("report-date");
      const path = dateFilter ? `/reports/calendar?report_date=${dateFilter}` : "/reports/calendar";
      const data = await api(path);
      renderAppointmentsTable(data);
    } catch (error) {
      renderDashboardError("Reporte calendario", error.message);
    }
  });

  document.getElementById("report-history-btn")?.addEventListener("click", async () => {
    let username = readNonEmpty("report-history-patient-id");
    if (!username && currentUser.role === "patient") username = currentUser.username;
    if (!username) {
      renderDashboardError("Reporte historial", "Ingresa usuario de paciente para el reporte de historial");
      return;
    }
    try {
      const data = await api(`/reports/clinical-history/by-username/${encodeURIComponent(username)}`);
      const patientSummary = data?.patient?.full_name
        ? data.patient.full_name
        : `Paciente: ${username}`;
      renderClinicalEntries(data.entries, "Reporte historial clinico", patientSummary);
    } catch (error) {
      renderDashboardError("Reporte historial", error.message);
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
