const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"];
const COLORS = ["#17614a", "#2b5c9e", "#9a4a1c", "#75408f", "#9b2f4d", "#4f6219", "#1b6675", "#5b5148"];
const PIXELS_PER_MINUTE = 0.8;

const $ = (id) => document.getElementById(id);
let courses = [];
let ownSections = loadOwnSections();
let schedules = [];
let current = 0;

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  // textContent, not innerHTML, so course data can never inject markup.
  if (text !== undefined) node.textContent = text;
  return node;
}

function addCheckbox(parent, name, value, text) {
  const label = element("label");
  const input = element("input");
  input.type = "checkbox";
  input.name = name;
  input.value = value;
  label.append(input, element("span", "", text));
  parent.append(label);
}

function checkedValues(name) {
  return [...document.querySelectorAll(`input[name="${name}"]:checked`)].map((i) => i.value);
}

// Show only the chosen semester's courses, keeping any that are still ticked.
function showCourses() {
  const checked = checkedValues("course");
  const own = new Set(ownSections.map((section) => section.course_code));
  const offered = courses.filter(
    (course) => course.terms.includes($("term").value) || own.has(course.code)
  );
  const extra = [...own]
    .filter((code) => !courses.some((course) => course.code === code))
    .sort()
    .map((code) => ({ code, title: "(added by you)" }));

  $("courses").replaceChildren();
  [...offered, ...extra].forEach((c) =>
    addCheckbox($("courses"), "course", c.code, `${c.code} ${c.title}`)
  );
  document.querySelectorAll('input[name="course"]').forEach((input) => {
    input.checked = checked.includes(input.value);
  });
}

function loadOwnSections() {
  try {
    return JSON.parse(localStorage.getItem("ownSections")) || [];
  } catch {
    return []; // storage can be blocked or hold bad data
  }
}

function saveOwnSections() {
  try {
    localStorage.setItem("ownSections", JSON.stringify(ownSections));
  } catch {
    // The times still work until the page is closed.
  }
  showOwnSections();
  showCourses();
}

function showOwnSections() {
  $("own-list").replaceChildren(
    ...ownSections.map((section) => {
      const item = element("li");
      const remove = element("button", "", "Remove");
      remove.type = "button";
      remove.addEventListener("click", () => {
        ownSections = ownSections.filter((other) => other !== section);
        saveOwnSections();
      });
      item.append(element("span", "", describe(section)), remove);
      return item;
    })
  );
}

function addOwnSection(event) {
  event.preventDefault();
  const say = (text) => { $("own-message").textContent = text; };
  const code = $("own-course").value.trim().toUpperCase().match(/^([A-Z]+)\s*(\d+)$/);
  const days = checkedValues("own-day");
  const start = toMinutes($("own-start").value);
  const end = toMinutes($("own-end").value);
  if (!code) return say("Write the course like CS 442.");
  if (!days.length) return say("Pick at least one day.");
  if (end <= start) return say("The class must end after it starts.");

  const courseCode = `${code[1]} ${code[2]}`;
  const id = `${code[1]}${code[2]}-${$("own-section").value.trim().toUpperCase()}`;
  let section = ownSections.find((other) => other.id === id);
  if (!section) {
    section = { id, course_code: courseCode, instructor: "", meetings: [] };
    ownSections.push(section);
  }
  section.meetings.push(...days.map((day) => ({ day, start, end })));
  saveOwnSections();
  document.querySelectorAll('input[name="own-day"]').forEach((i) => { i.checked = false; });
  say(`Added ${id}.`);
}

function changeTerm() {
  showCourses();
  $("viewer").hidden = true;
  showMessage("Pick your courses, then find schedules that fit.");
}

function toMinutes(time) {
  if (!time) return null;
  const [hours, minutes] = time.split(":").map(Number);
  return hours * 60 + minutes;
}

function formatTime(minutes) {
  const hours = Math.floor(minutes / 60);
  const suffix = hours < 12 ? "AM" : "PM";
  return `${hours % 12 || 12}:${String(minutes % 60).padStart(2, "0")} ${suffix}`;
}

function showMessage(text) {
  $("message").textContent = text;
  $("message").hidden = !text;
}

function drawGrid(schedule) {
  const meetings = schedule.sections.flatMap((section, index) =>
    section.meetings.map((meeting) => ({ ...meeting, section, color: COLORS[index] }))
  );
  // Show 9 to 5 at least, and stretch to fit earlier or later classes.
  const firstHour = Math.min(9, ...meetings.map((m) => Math.floor(m.start / 60)));
  const lastHour = Math.max(17, ...meetings.map((m) => Math.ceil(m.end / 60)));
  const top = (minutes) => `${(minutes - firstHour * 60) * PIXELS_PER_MINUTE}px`;
  const height = `${(lastHour - firstHour) * 60 * PIXELS_PER_MINUTE}px`;

  const grid = $("grid");
  grid.replaceChildren(element("div"));
  DAYS.forEach((day) => grid.append(element("div", "day-name", day)));

  const hours = element("div", "column");
  hours.style.height = height;
  hours.style.borderLeft = "0";
  grid.append(hours);

  const columns = {};
  for (const day of DAYS) {
    columns[day] = element("div", "column");
    grid.append(columns[day]);
  }

  for (let hour = firstHour; hour < lastHour; hour++) {
    const label = element("div", "hour", `${hour % 12 || 12} ${hour < 12 ? "AM" : "PM"}`);
    label.style.top = top(hour * 60);
    hours.append(label);
    for (const day of DAYS) {
      const line = element("div", "line");
      line.style.top = top(hour * 60);
      columns[day].append(line);
    }
  }

  for (const meeting of meetings) {
    const block = element("div", "block");
    block.append(
      element("strong", "", meeting.section.course_code),
      element("div", "", formatTime(meeting.start))
    );
    block.style.top = top(meeting.start);
    block.style.height = `${(meeting.end - meeting.start) * PIXELS_PER_MINUTE}px`;
    block.style.background = meeting.color;
    columns[meeting.day].append(block);
  }
}

function describe(section) {
  const instructor = section.instructor ? `, ${section.instructor}` : "";
  const name = `${section.course_code}, section ${section.id}${instructor}`;
  if (!section.meetings.length) return `${name}: online`;
  const times = section.meetings
    .map((m) => `${m.day} ${formatTime(m.start)} to ${formatTime(m.end)}`)
    .join(", ");
  return `${name}: ${times}`;
}

function showSchedule() {
  const schedule = schedules[current];
  const days = schedule.days_on_campus;
  $("position").textContent = `Schedule ${current + 1} of ${schedules.length}`;
  $("stats").textContent =
    `${days} ${days === 1 ? "day" : "days"} on campus, ${schedule.gap_minutes} min between classes`;
  $("prev").disabled = current === 0;
  $("next").disabled = current === schedules.length - 1;
  drawGrid(schedule);
  $("sections").replaceChildren(
    ...schedule.sections.map((section) => element("li", "", describe(section)))
  );
}

async function findSchedules(event) {
  event.preventDefault();
  $("viewer").hidden = true;
  const courseCodes = checkedValues("course");
  if (!courseCodes.length) return showMessage("Pick at least one course.");
  if (courseCodes.length > 8) return showMessage("Pick at most 8 courses.");
  if (!$("break-start").value !== !$("break-end").value) {
    return showMessage("Set both the start and the end of your break.");
  }

  try {
    const response = await fetch("/api/schedules", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        course_codes: courseCodes,
        sort_by: $("sort-by").value,
        term: $("term").value,
        custom_sections: ownSections.filter((s) => courseCodes.includes(s.course_code)),
        constraints: {
          earliest_start: toMinutes($("earliest").value),
          latest_end: toMinutes($("latest").value),
          days_off: checkedValues("day"),
          break_start: toMinutes($("break-start").value),
          break_end: toMinutes($("break-end").value),
        },
      }),
    });
    const data = await response.json();
    if (!response.ok) {
      return showMessage(
        typeof data.detail === "string" ? data.detail : "That request wasn't valid."
      );
    }
    if (data.blocked_courses.length) {
      return showMessage(`No section fits your limits for: ${data.blocked_courses.join(", ")}.`);
    }
    if (!data.schedules.length) {
      return showMessage("No schedule works with these choices. Try dropping a course or loosening a limit.");
    }

    schedules = data.schedules;
    current = 0;
    const notes = [];
    if (data.truncated) {
      notes.push(`Search stopped after ${data.total_found} schedules, so a better one may exist.`);
    }
    if (data.total_found > schedules.length) {
      notes.push(`Showing the best ${schedules.length} of ${data.total_found}.`);
    }
    showMessage(notes.join(" "));
    $("viewer").hidden = false;
    showSchedule();
  } catch {
    showMessage("Couldn't reach the server. Is it running?");
  }
}

async function start() {
  DAYS.forEach((day) => addCheckbox($("days"), "day", day, day));
  $("term").addEventListener("change", changeTerm);
  DAYS.forEach((day) => addCheckbox($("own-days"), "own-day", day, day));
  showOwnSections();
  $("own-form").addEventListener("submit", addOwnSection);
  $("form").addEventListener("submit", findSchedules);
  $("prev").addEventListener("click", () => { current--; showSchedule(); });
  $("next").addEventListener("click", () => { current++; showSchedule(); });
  try {
    courses = await (await fetch("/api/courses")).json();
    showCourses();
  } catch {
    showMessage("Couldn't load the courses. Is the server running?");
  }
}

start();
