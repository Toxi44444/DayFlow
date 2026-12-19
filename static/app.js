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
    const detail = Array.isArray(body.detail)
      ? body.detail.map((item) => item.msg).filter(Boolean).join(" ")
      : body.detail;
    throw new Error(detail || `Ошибка ${response.status}`);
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
  showBirthDateError(
    "Неправильная дата рождения. Допустимы даты с 01.01.1950 по сегодняшний день."
  );
});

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
    document.querySelector("#tarot-name").textContent = fortune.tarot_card;
    document.querySelector("#tarot-meaning").textContent = fortune.tarot_meaning;
    document.querySelector("#dice-value").textContent = fortune.dice;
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
    row.querySelector(".delete-habit").addEventListener("click", async () => {
      if (!confirm("Удалить эту привычку?")) return;
      await api(`/habits/${entry.habit_id}`, { method: "DELETE" });
      loadSelectedDay();
      showToast("Привычка удалена");
    });

    habitList.appendChild(row);
  });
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

document.querySelector("#reroll-button").addEventListener("click", async () => {
  try {
    const fortune = await api(`/daily/${localISO(state.selectedDate)}/reroll`, {
      method: "POST",
    });
    document.querySelector("#tarot-name").textContent = fortune.tarot_card;
    document.querySelector("#tarot-meaning").textContent = fortune.tarot_meaning;
    document.querySelector("#dice-value").textContent = fortune.dice;
  } catch (error) {
    showToast(error.message);
  }
});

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

  if (birthDate && (birthDate < "1950-01-01" || birthDate > localISO(new Date()))) {
    showBirthDateError(
      "Неправильная дата рождения. Допустимы даты с 01.01.1950 по сегодняшний день."
    );
    return;
  }

  const interests = document.querySelector("#profile-interests").value
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);

  try {
    const profile = await api("/profile/", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: document.querySelector("#profile-name").value || null,
        birth_date: birthDate,
        interests,
      }),
    });
    document.querySelector("#profile-age").textContent =
      profile.age === null ? "—" : profile.age;
    document.querySelector("#profile-zodiac").textContent =
      profile.zodiac_sign || "—";
    loadSelectedDay();
    showToast("Профиль сохранён");
  } catch (error) {
    if (birthDate && error.message.includes("Дата рождения")) {
      showBirthDateError(error.message);
    } else {
      showToast(error.message);
    }
  }
});

async function loadNews() {
  const newsList = document.querySelector("#news-list");
  newsList.innerHTML = `<div class="empty-state">Загрузка новостей...</div>`;
  try {
    const articles = await api("/news/");
    if (!articles.length) {
      newsList.innerHTML = `<div class="empty-state">Новостей пока нет. Нажмите «Обновить».</div>`;
      return;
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
  } catch (error) {
    newsList.innerHTML = `<div class="empty-state">${error.message}</div>`;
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
    await api("/news/refresh", { method: "POST" });
    await loadNews();
    showToast("Новости обновлены");
  } catch (error) {
    showToast(error.message);
  }
});

document.querySelector('[data-section="news"]').addEventListener("click", loadNews);
document.querySelector('[data-section="profile"]').addEventListener("click", loadProfile);

renderCalendar();
loadSelectedDay();
