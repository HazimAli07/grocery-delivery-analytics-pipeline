const id = (key) => document.getElementById(key);
const values = {
  volume: { from: (slot) => slot[2], format: integer },
  size: { from: (slot) => slot[3] / slot[2], format: decimal },
  reorders: { from: (slot) => slot[4] / slot[3], format: percentage },
};
const colors = ["#f3debd", "#e9bd87", "#df9258", "#c76639", "#a8442b", "#7b3025"];
const hourLabel = (hour) => String(hour).padStart(2, "0") + ":00";

function integer(number) { return new Intl.NumberFormat("en-CA").format(number); }
function decimal(number) { return number.toFixed(1); }
function percentage(number) { return (100 * number).toFixed(1) + "%"; }

function node(tag, text = "", attrs = {}) {
  const element = document.createElement(tag);
  element.textContent = text;
  for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, value);
  return element;
}

async function initialize() {
  const response = await fetch(new URL("evidence.json", import.meta.url));
  if (!response.ok) throw new Error("Evidence unavailable");
  const evidence = await response.json();
  id("basket-count").textContent = integer(evidence.baskets);
  id("line-count").textContent = integer(evidence.items);
  id("coverage").textContent = integer(evidence.orders) + " order headers and " + integer(evidence.users) +
    " anonymous shoppers are in the release. The heatmap uses only orders with item lists. " +
    integer(evidence.ordersWithoutItems) + " held-out order headers have no published items.";

  let selected = evidence.cells.reduce((best, slot, index) => slot[2] > evidence.cells[best][2] ? index : best, 0);
  const cells = [];
  const top = node("tr");
  top.append(node("th", "Day", { scope: "col" }));
  for (let hour = 0; hour < 24; hour += 1) top.append(node("th", String(hour).padStart(2, "0"), { scope: "col" }));
  const head = node("thead");
  head.append(top);
  const tbody = node("tbody");

  function setSlot(index) {
    cells[selected].setAttribute("aria-pressed", "false");
    cells[selected].tabIndex = -1;
    selected = index;
    cells[selected].setAttribute("aria-pressed", "true");
    cells[selected].tabIndex = 0;
    const [day, hour, orders, items, reorders] = evidence.cells[selected];
    id("slot-name").textContent = "Day " + day + " · " + hourLabel(hour);
    id("receipt").replaceChildren(...[
      ["Orders", integer(orders)], ["Item lines", integer(items)],
      ["Average items per basket", decimal(items / orders)],
      ["Reordered item share", percentage(reorders / items)],
    ].map(([label, value]) => {
      const entry = node("div");
      entry.append(node("dt", label), node("dd", value));
      return entry;
    }));
    const departments = evidence.departmentSlots.filter(([slot]) => slot === selected).slice(0, 5);
    const highest = departments[0][2];
    id("departments").replaceChildren(...departments.map(([, department, count]) => {
      const row = node("li");
      const mark = node("span");
      mark.style.width = percentage(count / highest);
      const bar = node("span", "", { class: "fill", "aria-hidden": "true" });
      bar.append(mark);
      row.append(node("span", evidence.departments[department]), bar, node("strong", integer(count)));
      return row;
    }));
  }

  for (let day = 0; day < 7; day += 1) {
    const row = node("tr");
    row.append(node("th", String(day), { scope: "row", "aria-label": "Day " + day }));
    for (let hour = 0; hour < 24; hour += 1) {
      const i = day * 24 + hour;
      const item = node("td");
      const button = node("button", "", { type: "button", class: "cell", tabindex: "-1", "aria-pressed": "false" });
      item.append(button);
      row.append(item);
      cells.push(button);
      button.addEventListener("click", () => setSlot(i));
      button.addEventListener("keydown", (event) => {
        const deltas = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -24, ArrowDown: 24 };
        const delta = deltas[event.key];
        if (delta === undefined) return;
        event.preventDefault();
        const next = Math.max(0, Math.min(cells.length - 1, i + delta));
        setSlot(next);
        cells[next].focus();
      });
    }
    tbody.append(row);
  }
  id("heatmap").append(head, tbody);

  function colorize() {
    const metric = values[id("metric").value];
    const data = evidence.cells.map(metric.from);
    const min = Math.min(...data);
    const max = Math.max(...data);
    for (const [i, button] of cells.entries()) {
      const [day, hour] = evidence.cells[i];
      const ratio = (data[i] - min) / (max - min || 1);
      button.style.backgroundColor = colors[Math.min(colors.length - 1, Math.floor(ratio * colors.length))];
      const label = "Day " + day + ", " + hourLabel(hour) + ", " + metric.format(data[i]);
      button.setAttribute("aria-label", label);
      button.title = label;
    }
    const swatches = node("span", "", { class: "palette", "aria-hidden": "true" });
    for (const color of colors) {
      const swatch = node("span");
      swatch.style.backgroundColor = color;
      swatches.append(swatch);
    }
    id("legend").replaceChildren(node("span", metric.format(min)), swatches, node("span", metric.format(max)));
  }

  id("metric").addEventListener("change", colorize);
  colorize();
  setSlot(selected);
  id("clock").hidden = false;
  id("status").hidden = true;
}

initialize().catch((error) => {
  id("status").textContent = "Basket evidence could not be loaded. The source and analysis are available in the GitHub repository.";
  console.error(error);
});
