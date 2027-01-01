const scenes = [
  ["village", "Village"], ["jungle", "Jungle exploration"], ["nether", "Nether fortress"],
  ["end", "End city"], ["ancient", "Ancient city"], ["forest", "Nether forest"],
  ["ocean", "Ocean monument"],
];
const stage = document.querySelector(".stage");
const poster = document.querySelector(".poster");
const picker = document.querySelector(".thumbnails");
const play = document.querySelector(".play");
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
const source = "../assets/worlds.svg#";
let selected = 0;
let request = 0;
let timer;
let playing = !reducedMotion.matches;
let pointer;

function schedule() {
  clearTimeout(timer);
  if (playing && !document.hidden) timer = setTimeout(() => show(selected + 1), 8000);
}

function setPlaying(value) {
  playing = value;
  const label = playing ? "Pause autoplay" : "Resume autoplay";
  play.setAttribute("aria-label", label);
  play.title = label;
  play.classList.toggle("paused", !playing);
  schedule();
}

function sceneImage(fragment, className) {
  const img = new Image();
  img.alt = "";
  img.draggable = false;
  img.className = className;
  img.src = source + fragment;
  return img;
}

async function show(index, announce = false) {
  clearTimeout(timer);
  selected = (index + scenes.length) % scenes.length;
  const target = selected;
  const version = ++request;
  const [key, name] = scenes[target];
  const frame = sceneImage(reducedMotion.matches ? "still-" + key : key, "frame");
  try {
    await frame.decode();
  } catch {
    if (version !== request) return;
    selected = Number(stage.dataset.scene || 0);
    document.querySelector("#announcement").textContent = "The scene could not be loaded.";
    setPlaying(false);
    return;
  }
  if (version !== request) return;
  // Keep the outgoing image opaque until the incoming image covers it.
  const previous = [...stage.querySelectorAll(".frame")];
  stage.insertBefore(frame, stage.querySelector(".lettering"));
  frame.getBoundingClientRect();
  frame.classList.add("visible");
  setTimeout(() => previous.forEach(img => img.remove()), reducedMotion.matches ? 0 : 480);
  poster.hidden = true;
  stage.dataset.scene = target;
  stage.setAttribute("aria-label", "Gowtham J, " + name + ". Use the left and right arrow keys to change scenes.");
  document.querySelector("h2").textContent = name;
  document.querySelector(".count b").textContent = String(target + 1).padStart(2, "0");
  [...picker.children].forEach((button, i) => {
    if (i === target) button.setAttribute("aria-current", "true");
    else button.removeAttribute("aria-current");
  });
  if (announce) document.querySelector("#announcement").textContent = name + ", scene " + (target + 1) + " of 7.";
  schedule();
}

for (const [i, [key, name]] of scenes.entries()) {
  const button = document.createElement("button");
  button.type = "button";
  const thumbnail = new Image();
  thumbnail.alt = "";
  thumbnail.src = key === "village" ? source + "still-village" : "thumbs/" + key + ".webp";
  button.append(thumbnail, document.createTextNode(name));
  button.addEventListener("click", () => show(i, true));
  picker.append(button);
}

document.querySelector(".prev").addEventListener("click", () => show(selected - 1, true));
document.querySelector(".next").addEventListener("click", () => show(selected + 1, true));
play.addEventListener("click", () => setPlaying(!playing));
document.querySelector("section").addEventListener("keydown", event => {
  if (event.altKey || event.ctrlKey || event.metaKey) return;
  const delta = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
  if (delta) {
    event.preventDefault();
    show(selected + delta, true);
  }
});
stage.addEventListener("pointerdown", event => {
  if (!event.isPrimary || event.button !== 0) return;
  pointer = { id: event.pointerId, x: event.clientX, y: event.clientY };
  stage.setPointerCapture(event.pointerId);
  clearTimeout(timer);
});
stage.addEventListener("pointerup", event => {
  if (pointer?.id !== event.pointerId) return;
  const dx = event.clientX - pointer.x;
  const dy = event.clientY - pointer.y;
  pointer = null;
  if (Math.abs(dx) > Math.min(50, stage.clientWidth * .12) && Math.abs(dx) > Math.abs(dy)) {
    show(selected - Math.sign(dx), true);
  } else schedule();
});
stage.addEventListener("lostpointercapture", () => {
  if (pointer) { pointer = null; schedule(); }
});
document.addEventListener("visibilitychange", schedule);
reducedMotion.addEventListener("change", event => {
  setPlaying(!event.matches);
  show(selected);
});

async function start() {
  const name = sceneImage("lettering", "lettering");
  await name.decode();
  stage.append(name);
  await show(0);
  document.querySelector(".interface").hidden = false;
  setPlaying(playing);
}
start().catch(() => { poster.hidden = false; });
