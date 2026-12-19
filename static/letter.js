const form = document.querySelector("form");
const send = form.querySelector("[type=submit]");
const marks = form.querySelectorAll("[aria-pressed]");
const nameField = form.querySelector("input");
const dialog = document.querySelector("dialog");
const parcel = dialog.querySelector(".parcel");
const greeting = dialog.querySelector("section");
const closeButton = dialog.querySelector("button");
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
const header = document.querySelector("header");
let previousScroll;
let pending;

if (!reduced.matches) {
  for (let n = 0; n < 48; n++) {
    const flake = document.createElement("span");
    flake.className = "snow";
    flake.style.left = Math.random() * 100 + "%";
    flake.style.width = 2 + Math.random() * 3 + "px";
    flake.style.animationDuration = 8 + Math.random() * 12 + "s";
    flake.style.animationDelay = -Math.random() * 20 + "s";
    header.append(flake);
  }
}

for (const mark of marks) {
  mark.onclick = () => {
    const selected = mark.getAttribute("aria-pressed") === "true";
    marks.forEach(item => item.setAttribute("aria-pressed", item === mark && !selected));
    document.querySelector(".seal").textContent = selected ? "❄" : mark.firstChild.textContent;
    if (!selected && !reduced.matches) {
      mark.firstChild.animate([
        {transform:"translateY(-15px) rotate(-12deg) scale(1.2)"},
        {transform:"scale(.92)",offset:.72},
        {transform:"none"}
      ], {duration:420});
    }
  };
}
function sign() {
  const name = nameField.value.trim();
  document.querySelector(".signature").textContent = name ? "С любовью, " + name : "";
}
sign();
form.oninput = ({target}) => {
  target.setCustomValidity(target.required && !target.value.trim() ? "Заполни это поле" : "");
  sign();
};
function reveal() {
  parcel.hidden = true;
  greeting.hidden = false;
  closeButton.focus();
}
dialog.onclose = () => {
  clearTimeout(pending);
  send.disabled = false;
  send.textContent = "Отправить в Великий Устюг";
  scrollTo({top:previousScroll,behavior:"instant"});
  send.focus({preventScroll:true});
};
closeButton.onclick = () => dialog.close();
const notice = form.querySelector(".notice");
let lastBody, letterId, hint;
async function connect() {
  try {
    const response = await fetch("/health", {cache:"no-store"});
    const status = await response.json();
    if (!response.ok || !status.ok) throw Error();
    hint = status.preview ? "Предпросмотр · Письмо останется на этом экране"
      : "Письмо увидит семейный помощник Деда Мороза";
    notice.textContent = hint;
    send.disabled = false;
  } catch {
    notice.textContent = "Нет связи с почтой. Обнови страницу после запуска сервера.";
  }
}
form.onsubmit = async event => {
  event.preventDefault();
  if (send.disabled) return;
  previousScroll = scrollY;
  send.disabled = true;
  send.textContent = "Снеговик несёт письмо…";
  notice.textContent = hint;
  const [good, mischief, wish, backup] = Array.from(form.querySelectorAll("textarea"), field => field.value.trim());
  const name = nameField.value.trim();
  const stamp = form.querySelector('[aria-pressed="true"]')?.lastChild.textContent.trim() || "";
  const body = JSON.stringify({name, good, mischief, wish, backup, stamp, website:form.elements.website.value});
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 30000);
  const controls = form.querySelectorAll("textarea,input,[aria-pressed]");
  controls.forEach(field => field.disabled = true);
  let error = "Не удалось подтвердить доставку. Письмо осталось здесь. При повторе возможна копия.";
  try {
    if (lastBody !== body) {
      letterId = crypto.randomUUID();
      lastBody = body;
    }
    const response = await fetch("/api/letters", {
      method:"POST", headers:{"Content-Type":"application/json"},
      body:JSON.stringify({...JSON.parse(body), id:letterId}), signal:controller.signal
    });
    if (response.status === 429) error = "Почта перегружена. Попробуй через минуту.";
    if (response.status === 422) error = "Проверь имя, пожелание и длину ответов.";
    if ([502,503].includes(response.status)) error = "Почта не приняла письмо. Текст остался здесь. Попробуй позже.";
    if (!response.ok) throw Error();
    const result = await response.json();
    if (!result.delivered && !result.preview) throw Error();
    greeting.querySelector("small").textContent = result.delivered ? "Доставлено" : "Предпросмотр · Письмо не отправлено";
    lastBody = null;
  } catch {
    notice.textContent = error;
    send.disabled = false;
    send.textContent = "Отправить в Великий Устюг";
    return;
  } finally {
    clearTimeout(timer);
    controls.forEach(field => field.disabled = false);
  }
  greeting.querySelector("h2").textContent = "С Новым годом, " + name + "!";
  greeting.hidden = true;
  parcel.hidden = false;
  if (!reduced.matches && header.getBoundingClientRect().bottom <= 0) {
    scrollTo({top:0,behavior:"instant"});
  }
  const scene = header.querySelector("img").getBoundingClientRect();
  parcel.style.setProperty("--dx", scene.width * .48 - innerWidth / 2 + "px");
  parcel.style.setProperty("--dy", scene.top + scene.height * .36 - innerHeight / 2 + "px");
  dialog.showModal();
  if (reduced.matches) reveal();
  else pending = setTimeout(reveal, 3300);
};
connect();
