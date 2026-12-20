const state = {
  month: new Date(),
  selectedDate: new Date(),
};

const monthTitle = document.querySelector("#month-title");
const calendarGrid = document.querySelector("#calendar-grid");
const selectedDateTitle = document.querySelector("#selected-date-title");
const habitList = document.querySelector("#habit-list");
const taskList = document.querySelector("#task-list");
const habitDialog = document.querySelector("#habit-dialog");
const habitForm = document.querySelector("#habit-form");
const habitHistoryDialog = document.querySelector("#habit-history-dialog");

function localISO(date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function formatSelectedDate(date) {
  return new Intl.DateTimeFormat("ru-RU", {
    weekday: "long",
    day: "numeric",
    month: "long",
  }).format(date);
}

function showToast(message) {
  const toast = document.querySelector("#toast");
  toast.textContent = message;
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 1800);
}

async function api(path, options = {}) {
  const response = await fetch(path, options);
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const errors = Array.isArray(body.detail) ? body.detail : [];
    const birthDateErrors = errors.filter((item) => item.loc?.includes("birth_date"));
    if (birthDateErrors.some((item) => item.type === "missing")) {
      throw new Error("Укажите дату рождения.");
    }
    if (birthDateErrors.some((item) => item.type === "value_error")) {
      throw new Error(
        "Неправильная дата рождения. Допустимы даты с 01.01.1950 по сегодняшний день."
      );
    }
    if (birthDateErrors.length) {
      throw new Error("Укажите корректную дату рождения.");
    }
    if (errors.some((item) => item.loc?.includes("name"))) {
      throw new Error("Имя может содержать только буквы без пробелов.");
    }
    if (errors.some((item) => item.loc?.includes("interests"))) {
      throw new Error("Каждый интерес может содержать только буквы без пробелов.");
    }

    const detail = errors
      .map((item) => item.msg?.replace(/^Value error,\s*/, ""))
      .filter(Boolean)
      .join(" ");
    throw new Error(
      detail ||
      (typeof body.detail === "string" ? body.detail : `Ошибка ${response.status}`)
    );
  }
  if (response.status === 204) return null;
  return response.json();
}

const birthDateInput = document.querySelector("#profile-birth-date");
const birthDateError = document.querySelector("#birth-date-error");
birthDateInput.max = localISO(new Date());

function showBirthDateError(message = "") {
  birthDateError.textContent = message;
  birthDateError.hidden = !message;
  birthDateInput.classList.toggle("invalid", Boolean(message));
  birthDateInput.setAttribute("aria-invalid", String(Boolean(message)));
}

birthDateInput.addEventListener("input", () => showBirthDateError());
birthDateInput.addEventListener("invalid", (event) => {
  event.preventDefault();
  showBirthDateError(birthDateInput.validity.valueMissing
    ? "Укажите дату рождения."
    : "Неправильная дата рождения. Допустимы даты с 01.01.1950 по сегодняшний день.");
});

const profileNameInput = document.querySelector("#profile-name");
const profileInterestsInput = document.querySelector("#profile-interests");
const profileNameError = document.querySelector("#profile-name-error");
const profileInterestsError = document.querySelector("#profile-interests-error");

function showFieldError(input, errorElement, message = "") {
  errorElement.textContent = message;
  errorElement.hidden = !message;
  input.classList.toggle("invalid", Boolean(message));
  input.setAttribute("aria-invalid", String(Boolean(message)));
}

function containsOnlyLetters(value) {
  const characters = [...value];
  return characters.length > 0
    && characters.some((character) => /\p{L}/u.test(character))
    && characters.every((character) => /[\p{L}\p{M}]/u.test(character));
}

profileNameInput.addEventListener("input", () =>
  showFieldError(profileNameInput, profileNameError)
);
profileInterestsInput.addEventListener("input", () =>
  showFieldError(profileInterestsInput, profileInterestsError)
);

function renderCalendar() {
  const year = state.month.getFullYear();
  const month = state.month.getMonth();
  monthTitle.textContent = new Intl.DateTimeFormat("ru-RU", {
    month: "long",
    year: "numeric",
  }).format(state.month);

  const first = new Date(year, month, 1);
  const mondayOffset = (first.getDay() + 6) % 7;
  const start = new Date(year, month, 1 - mondayOffset);
  calendarGrid.innerHTML = "";

  for (let index = 0; index < 42; index++) {
    const date = new Date(start);
    date.setDate(start.getDate() + index);
    const button = document.createElement("button");
    button.className = "day-button";
    button.textContent = date.getDate();
    button.dataset.date = localISO(date);

    if (date.getMonth() !== month) button.classList.add("other-month");
    if (localISO(date) === localISO(new Date())) button.classList.add("today");
    if (localISO(date) === localISO(state.selectedDate)) button.classList.add("selected");

    button.addEventListener("click", () => {
      state.selectedDate = date;
      state.month = new Date(date.getFullYear(), date.getMonth(), 1);
      renderCalendar();
      loadSelectedDay();
    });
    calendarGrid.appendChild(button);
  }
}

async function loadSelectedDay() {
  selectedDateTitle.textContent = formatSelectedDate(state.selectedDate);
  const date = localISO(state.selectedDate);

  try {
    const entries = await api(`/habits/calendar/${date}`);
    renderHabits(entries);
  } catch (error) {
    habitList.innerHTML = `<div class="empty-state">${error.message}</div>`;
  }

  try {
    const tasks = await api(`/tasks/?task_date=${date}`);
    renderTasks(tasks);
  } catch (error) {
    taskList.innerHTML = `<div class="empty-state">${error.message}</div>`;
  }

  try {
    const fortune = await api(`/daily/${date}`);
    document.querySelector("#zodiac-name").textContent = fortune.zodiac_sign;
    document.querySelector("#horoscope-text").textContent = fortune.horoscope;
    document.querySelector("#daily-intention").value = fortune.intention || "";
    document.querySelector("#delete-intention").disabled = !fortune.intention;
    document.querySelector("#tarot-name").textContent = fortune.tarot_card || "Карта не выбрана";
    document.querySelector("#tarot-meaning").textContent = fortune.tarot_meaning || "";
    document.querySelector("#dice-value").textContent = fortune.dice ?? "?";
    document.querySelector("#draw-tarot").textContent =
      fortune.tarot_card ? "Карта уже выбрана" : "Выбрать карту";
    document.querySelector("#draw-tarot").disabled = Boolean(fortune.tarot_card);
    document.querySelector("#roll-dice").textContent =
      fortune.dice === null ? "Бросить кубик" : "Бросить ещё раз";
  } catch (error) {
    showToast(error.message);
  }
}

function renderHabits(entries) {
  if (!entries.length) {
    habitList.innerHTML = `<div class="empty-state">На этот день привычек пока нет.</div>`;
    return;
  }

  habitList.innerHTML = "";
  entries.forEach((entry) => {
    const row = document.createElement("div");
    row.className = `habit-row${entry.is_completed ? " completed" : ""}`;
    row.innerHTML = `
      <button class="habit-check" title="Отметить выполнение" aria-label="Отметить выполнение">✓</button>
      <div>
        <h3>${escapeHTML(entry.title)}</h3>
        <p>${escapeHTML(entry.description || "Без описания")}</p>
      </div>
      <div class="habit-actions">
        <button class="text-button edit-habit" title="Изменить">Изменить</button>
        <button class="text-button habit-history" title="Посмотреть историю">История</button>
        <button class="text-button delete-habit" title="Удалить">Удалить</button>
      </div>
    `;

    row.querySelector(".habit-check").addEventListener("click", async () => {
      await api(`/habits/${entry.habit_id}/completions/${localISO(state.selectedDate)}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ is_completed: !entry.is_completed }),
      });
      loadSelectedDay();
      showToast(entry.is_completed ? "Отметка снята" : "Привычка выполнена");
    });

    row.querySelector(".edit-habit").addEventListener("click", () =>
      openEntryDialog("habit", entry)
    );
    row.querySelector(".habit-history").addEventListener("click", () =>
      showHabitHistory(entry.habit_id, entry.title)
    );
    row.querySelector(".delete-habit").addEventListener("click", async () => {
      if (!confirm("Удалить эту привычку?")) return;
      await api(`/habits/${entry.habit_id}`, { method: "DELETE" });
      loadSelectedDay();
      showToast("Привычка удалена");
    });

    habitList.appendChild(row);
  });
}

async function showHabitHistory(habitId, title) {
  const historyList = document.querySelector("#habit-history-list");
  document.querySelector("#habit-history-title").textContent = `История: ${title}`;
  historyList.innerHTML = `<div class="empty-state">Загрузка истории...</div>`;
  habitHistoryDialog.showModal();

  try {
    const history = await api(`/habits/${habitId}/completions`);
    if (!history.length) {
      historyList.innerHTML = `<div class="empty-state">Отметок пока нет.</div>`;
      return;
    }

    historyList.innerHTML = "";
    history.forEach((entry) => {
      const row = document.createElement("div");
      row.className = `history-entry${entry.is_completed ? "" : " incomplete"}`;
      const date = new Date(`${entry.date}T00:00:00`);
      row.innerHTML = `
        <span>${escapeHTML(new Intl.DateTimeFormat("ru-RU").format(date))}</span>
        <strong>${entry.is_completed ? "Выполнено" : "Не выполнено"}</strong>
      `;
      historyList.appendChild(row);
    });
  } catch (error) {
    historyList.innerHTML = `<div class="empty-state">${escapeHTML(error.message)}</div>`;
  }
}

function renderTasks(tasks) {
  if (!tasks.length) {
    taskList.innerHTML = `<div class="empty-state">На этот день задач пока нет.</div>`;
    return;
  }

  taskList.innerHTML = "";
  tasks.forEach((task) => {
    const row = document.createElement("div");
    row.className = `habit-row${task.is_completed ? " completed" : ""}`;
    row.innerHTML = `
      <button class="habit-check" title="Отметить выполнение" aria-label="Отметить выполнение">✓</button>
      <div>
        <h3>${escapeHTML(task.title)}</h3>
        <p>${escapeHTML(task.description || "Без описания")}</p>
      </div>
      <div class="habit-actions">
        <button class="text-button edit-task" title="Изменить">Изменить</button>
        <button class="text-button delete-task" title="Удалить">Удалить</button>
      </div>
    `;

    row.querySelector(".habit-check").addEventListener("click", async () => {
      try {
        await api(`/tasks/${task.id}`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ is_completed: !task.is_completed }),
        });
        await loadSelectedDay();
      } catch (error) {
        showToast(error.message);
      }
    });

    row.querySelector(".edit-task").addEventListener("click", () =>
      openEntryDialog("task", task)
    );
    row.querySelector(".delete-task").addEventListener("click", async () => {
      if (!confirm("Удалить задачу этого дня?")) return;
      try {
        await api(`/tasks/${task.id}`, { method: "DELETE" });
        await loadSelectedDay();
        showToast("Задача удалена");
      } catch (error) {
        showToast(error.message);
      }
    });

    taskList.appendChild(row);
  });
}

function escapeHTML(value) {
  const element = document.createElement("div");
  element.textContent = value;
  return element.innerHTML;
}

function openEntryDialog(type, entry = null) {
  const isTask = type === "task";
  document.querySelector("#entry-type").value = type;
  document.querySelector("#habit-dialog-title").textContent =
    entry
      ? (isTask ? "Изменить задачу" : "Изменить привычку")
      : (isTask ? "Задача на выбранный день" : "Новая привычка");
  document.querySelector("#habit-id").value = entry?.habit_id || entry?.id || "";
  document.querySelector("#habit-title").value = entry?.title || "";
  document.querySelector("#habit-description").value = entry?.description || "";
  habitDialog.showModal();
}

habitForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const entryType = document.querySelector("#entry-type").value;
  const isTask = entryType === "task";
  const habitId = document.querySelector("#habit-id").value;
  const payload = {
    title: document.querySelector("#habit-title").value,
    description: document.querySelector("#habit-description").value || null,
  };

  try {
    if (habitId) {
      await api(`${isTask ? "/tasks" : "/habits"}/${habitId}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      showToast(isTask ? "Задача изменена" : "Привычка изменена");
    } else if (isTask) {
      await api("/tasks/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...payload,
          scheduled_date: localISO(state.selectedDate),
        }),
      });
      showToast("Задача добавлена на выбранный день");
    } else {
      await api("/habits/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...payload, is_active: true }),
      });
      showToast("Привычка создана");
    }
    habitDialog.close();
    loadSelectedDay();
  } catch (error) {
    showToast(error.message);
  }
});

document.querySelector("#add-task-button").addEventListener("click", () =>
  openEntryDialog("task")
);
document.querySelector("#add-habit-button").addEventListener("click", () =>
  openEntryDialog("habit")
);
document.querySelector("#close-habit-dialog").addEventListener("click", () => habitDialog.close());

document.querySelector("#prev-month").addEventListener("click", () => {
  state.month = new Date(state.month.getFullYear(), state.month.getMonth() - 1, 1);
  renderCalendar();
});

document.querySelector("#next-month").addEventListener("click", () => {
  state.month = new Date(state.month.getFullYear(), state.month.getMonth() + 1, 1);
  renderCalendar();
});

document.querySelector("#draw-tarot").addEventListener("click", async () => {
  const button = document.querySelector("#draw-tarot");
  const requestedDate = localISO(state.selectedDate);
  button.disabled = true;
  try {
    const fortune = await api(`/daily/${requestedDate}/tarot`, {
      method: "POST",
    });
    if (requestedDate !== localISO(state.selectedDate)) {
      await loadSelectedDay();
      return;
    }
    document.querySelector("#tarot-name").textContent = fortune.tarot_card;
    document.querySelector("#tarot-meaning").textContent = fortune.tarot_meaning;
    button.textContent = "Карта уже выбрана";
  } catch (error) {
    if (requestedDate !== localISO(state.selectedDate)) {
      await loadSelectedDay();
      return;
    }
    showToast(error.message);
    if (error.message.includes("уже выбрана")) {
      button.textContent = "Карта уже выбрана";
    } else {
      button.disabled = false;
    }
  }
});

document.querySelector("#roll-dice").addEventListener("click", async () => {
  try {
    const fortune = await api(`/daily/${localISO(state.selectedDate)}/dice`, {
      method: "POST",
    });
    document.querySelector("#dice-value").textContent = fortune.dice;
    document.querySelector("#roll-dice").textContent = "Бросить ещё раз";
  } catch (error) {
    showToast(error.message);
  }
});

document.querySelector("#save-intention").addEventListener("click", async () => {
  const intentionInput = document.querySelector("#daily-intention");
  const selectedDate = localISO(state.selectedDate);
  const intention = intentionInput.value.trim();
  if (!intention) {
    showToast("Чтобы очистить намерение, нажмите «Удалить».");
    return;
  }

  try {
    const fortune = await api(`/daily/${selectedDate}/intention`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ intention }),
    });
    if (selectedDate !== localISO(state.selectedDate)) {
      await loadSelectedDay();
      return;
    }
    intentionInput.value = fortune.intention || "";
    document.querySelector("#delete-intention").disabled = !fortune.intention;
    showToast("Намерение сохранено");
  } catch (error) {
    showToast(error.message);
  }
});

document.querySelector("#delete-intention").addEventListener("click", async () => {
  const selectedDate = localISO(state.selectedDate);
  const button = document.querySelector("#delete-intention");
  button.disabled = true;
  try {
    const fortune = await api(`/daily/${selectedDate}/intention`, {
      method: "DELETE",
    });
    if (selectedDate !== localISO(state.selectedDate)) {
      await loadSelectedDay();
      return;
    }
    document.querySelector("#daily-intention").value = fortune.intention || "";
    showToast("Намерение удалено");
  } catch (error) {
    button.disabled = false;
    showToast(error.message);
  }
});

document.querySelector("#close-history-dialog").addEventListener("click", () =>
  habitHistoryDialog.close()
);

document.querySelectorAll(".nav-link").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".nav-link").forEach((item) => item.classList.remove("active"));
    document.querySelectorAll(".section").forEach((section) => section.classList.remove("active-section"));
    button.classList.add("active");
    document.querySelector(`#${button.dataset.section}-section`).classList.add("active-section");
  });
});

async function loadProfile() {
  try {
    const profile = await api("/profile/");
    document.querySelector("#profile-name").value = profile.name || "";
    document.querySelector("#profile-birth-date").value = profile.birth_date || "";
    document.querySelector("#profile-interests").value = (profile.interests || []).join(", ");
    document.querySelector("#profile-age").textContent =
      profile.age === null ? "—" : profile.age;
    document.querySelector("#profile-zodiac").textContent =
      profile.zodiac_sign || "—";
  } catch (error) {
    showToast(error.message);
  }
}

document.querySelector("#profile-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const birthDate = document.querySelector("#profile-birth-date").value || null;
  showBirthDateError();
  showFieldError(profileNameInput, profileNameError);
  showFieldError(profileInterestsInput, profileInterestsError);

  const name = profileNameInput.value;
  const rawInterests = profileInterestsInput.value;
  const interests = rawInterests ? rawInterests.split(",") : [];

  if (name && !containsOnlyLetters(name)) {
    showFieldError(
      profileNameInput,
      profileNameError,
      "Имя может содержать только буквы без пробелов."
    );
    return;
  }

  if (interests.some((interest) => !containsOnlyLetters(interest))) {
    showFieldError(
      profileInterestsInput,
      profileInterestsError,
      "Каждый интерес может содержать только буквы без пробелов. Разделяйте их запятыми."
    );
    return;
  }

  if (!birthDate) {
    showBirthDateError("Укажите дату рождения.");
    return;
  }

  if (birthDate < "1950-01-01" || birthDate > localISO(new Date())) {
    showBirthDateError(
      "Неправильная дата рождения. Допустимы даты с 01.01.1950 по сегодняшний день."
    );
    return;
  }

  try {
    const profile = await api("/profile/", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: name || null,
        birth_date: birthDate,
        interests,
      }),
    });
    document.querySelector("#profile-age").textContent =
      profile.age === null ? "—" : profile.age;
    document.querySelector("#profile-zodiac").textContent =
      profile.zodiac_sign || "—";
    await loadSelectedDay();
    const newsUpdated = await loadNews();
    showToast(
      newsUpdated
        ? "Профиль сохранён, новостная подборка обновлена"
        : "Профиль сохранён, но не удалось обновить новостную подборку"
    );
  } catch (error) {
    if (error.message.toLocaleLowerCase("ru").includes("дата рождения")) {
      showBirthDateError(error.message);
    } else if (error.message.startsWith("Имя")) {
      showFieldError(profileNameInput, profileNameError, error.message);
    } else if (error.message.startsWith("Каждый интерес")) {
      showFieldError(profileInterestsInput, profileInterestsError, error.message);
    } else {
      showToast(error.message);
    }
  }
});

function showNewsStatus(message, isError = true) {
  const status = document.querySelector("#news-status");
  status.textContent = message;
  status.classList.toggle("error", isError);
  status.hidden = !message;
}

async function loadNews() {
  const newsList = document.querySelector("#news-list");
  newsList.innerHTML = `<div class="empty-state">Загрузка новостей...</div>`;
  try {
    const articles = await api("/news/");
    if (!articles.length) {
      newsList.innerHTML = `<div class="empty-state">Новостей пока нет. Нажмите «Обновить».</div>`;
      return true;
    }

    newsList.innerHTML = "";
    articles.forEach((article) => {
      const card = document.createElement("article");
      card.className = "news-card";
      card.innerHTML = `
        <div>
          <span class="news-meta">${escapeHTML(article.source)} · ${escapeHTML(article.category)}</span>
          <h2><a href="${escapeHTML(article.url)}" target="_blank" rel="noopener noreferrer">${escapeHTML(article.title)}</a></h2>
          ${article.summary ? `<p>${escapeHTML(article.summary)}</p>` : ""}
          <p class="news-reason">Почему выбрана: ${escapeHTML(article.reason)}</p>
        </div>
        <div class="feedback-actions">
          <button class="feedback-button interesting${article.rating === "interesting" ? " active" : ""}" title="Интересно">Интересно</button>
          <button class="feedback-button not-interesting${article.rating === "not_interesting" ? " active" : ""}" title="Не интересно">Не интересно</button>
        </div>
      `;

      card.querySelector(".interesting").addEventListener("click", () =>
        setNewsFeedback(article.id, "interesting")
      );
      card.querySelector(".not-interesting").addEventListener("click", () =>
        setNewsFeedback(article.id, "not_interesting")
      );
      newsList.appendChild(card);
    });
    return true;
  } catch (error) {
    newsList.innerHTML = `<div class="empty-state">${escapeHTML(error.message)}</div>`;
    return false;
  }
}

async function setNewsFeedback(articleId, rating) {
  try {
    await api(`/news/${articleId}/feedback`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ rating }),
    });
    loadNews();
    showToast("Оценка сохранена");
  } catch (error) {
    showToast(error.message);
  }
}

document.querySelector("#refresh-news").addEventListener("click", async () => {
  try {
    const result = await api("/news/refresh", { method: "POST" });
    await loadNews();
    if (result.errors.length) {
      showNewsStatus(
        `Не все источники новостей доступны: ${result.errors
          .map((item) => `${item.source} — ${item.message}`)
          .join(" ")}`
      );
    } else {
      showNewsStatus("");
      showToast("Новости обновлены");
    }
  } catch (error) {
    showNewsStatus(`Не удалось обновить новости: ${error.message}`);
  }
});

document.querySelector("#reset-news-adaptation").addEventListener("click", async () => {
  if (!confirm("Сбросить все оценки новостей и адаптацию подборки?")) return;
  try {
    await api("/news/feedback", { method: "DELETE" });
    await loadNews();
    showToast("Оценки сброшены");
  } catch (error) {
    showToast(error.message);
  }
});

document.querySelector('[data-section="news"]').addEventListener("click", loadNews);
document.querySelector('[data-section="profile"]').addEventListener("click", loadProfile);

renderCalendar();
loadSelectedDay();
