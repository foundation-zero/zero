async ({ machines, css }) => {
  // Draws a manual's state diagram as cards in place of its <pre class="mermaid">,
  // for manual_render.py: state_diagram.py has read the diagram's machines and
  // planned their routes; this lays each machine's cards out in a row in the page's
  // fonts, under the machine's name when it has one, routes the edges between them
  // and returns the drawing as an SVG that holds it in a <foreignObject>, so the
  // front-end shows it as drawn here without laying it out again.

  // Spacing from the Documentation page's Figma design, in px.
  const LANE_CLEARANCE = 32; // between the states and the labels of the lane nearest them
  const LANE_GAP = 52; // between the labels of adjacent lanes
  const INITIAL_INSET = 40; // left of the first state, for the initial-state dot
  const INITIAL_DOT = 7; // its radius
  const INITIAL_Y = 25; // its height below the top of the first state, level with the badge
  // Wide enough that nothing wraps for want of room while the cards are measured.
  const UNBOUNDED = 100_000;

  const SVG = "http://www.w3.org/2000/svg";
  const PARAMETER = /\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b/;
  const ARROW = "manual-diagram-arrow";

  const element = (tag, className, children = []) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    node.append(...children.filter((child) => child !== undefined));
    return node;
  };

  const svgElement = (tag, attributes = {}) => {
    const node = document.createElementNS(SVG, tag);
    Object.entries(attributes).forEach(([name, value]) => node.setAttribute(name, String(value)));
    return node;
  };

  // Parameter names as code, which the front-end links to the Controls page.
  const richText = (text) =>
    text
      .split(new RegExp(`(${PARAMETER.source})`, "g"))
      .map((part, i) => (i % 2 ? element("code", undefined, [part]) : part));

  // The front-end colours the badge and outlines the card in the mode's colour.
  const stateCard = ({ id, title, mode, sections }) => {
    const badge = element("span", "badge", [title]);
    const card = element("div", "state", [
      badge,
      element("hr"),
      ...sections.map(({ heading, items }) =>
        element("div", "section", [
          heading ? element("p", undefined, [heading]) : undefined,
          element(
            "ul",
            undefined,
            items.map((item) => element("li", undefined, richText(item))),
          ),
        ]),
      ),
    ]);
    card.dataset.state = id;
    if (mode) {
      badge.dataset.mode = mode;
      card.dataset.modeOutline = mode;
    }
    return card;
  };

  const transitionLabel = ({ label }) =>
    element(
      "div",
      "label",
      label.map((line) => element("span", undefined, richText(line))),
    );

  // One machine's row of cards, with its edges and their labels, laid out by layOut
  // once the drawing is in the page.
  const machineBlock = ({ diagram, edges }, index) => {
    const arrow = `${ARROW}-${index}`;
    const lines = svgElement("svg", { class: "edges", "aria-hidden": "true" });
    const marker = svgElement("marker", {
      id: arrow,
      viewBox: "0 0 10 10",
      refX: 9,
      refY: 5,
      markerWidth: 10,
      markerHeight: 10,
      markerUnits: "userSpaceOnUse",
      orient: "auto-start-reverse",
    });
    marker.append(svgElement("path", { d: "M1 1 L9 5 L1 9" }));
    const defs = svgElement("defs");
    defs.append(marker);
    lines.append(defs);

    const cards = diagram.states.map(stateCard);
    const row = element("div", "row", cards);
    const labels = edges.map(transitionLabel);
    const canvas = element("div", "canvas", [lines, row, ...labels]);
    const title = diagram.title ? element("p", "machine-title", [diagram.title]) : undefined;
    const block = element("div", "machine", [title, canvas]);

    return { diagram, edges, arrow, lines, cards, row, labels, block };
  };

  const layOut = ({ diagram, edges, arrow, lines, cards, row, labels }) => {
    const heights = labels.map((label) => label.offsetHeight);
    // Each lane is as tall as its tallest label. For one side of the row, gives the
    // distance from the row to each lane's centre, and to the outer edge of the last.
    const lanesOn = (side) =>
      edges
        .reduce((lanes, edge, i) => {
          if (edge.side === side) lanes[edge.lane] = Math.max(lanes[edge.lane] ?? 0, heights[i]);
          return lanes;
        }, [])
        .reduce(
          ({ centres, reach }, height) => {
            const centre = reach + (centres.length ? LANE_GAP : LANE_CLEARANCE) + height / 2;
            return { centres: [...centres, centre], reach: centre + height / 2 };
          },
          { centres: [], reach: 0 },
        );
    const above = lanesOn("top");
    const below = lanesOn("bottom");

    row.style.paddingTop = `${above.reach}px`;
    row.style.paddingBottom = `${below.reach}px`;
    row.style.paddingLeft = diagram.initial ? `${INITIAL_INSET}px` : "0";

    // The cards' offset parent is the canvas, with the row at its origin.
    const boxes = new Map(
      cards.map((card) => [
        card.dataset.state,
        {
          left: card.offsetLeft - row.offsetLeft,
          width: card.offsetWidth,
          bottom: card.offsetTop - row.offsetTop + card.offsetHeight,
        },
      ]),
    );
    const top = above.reach;
    const bottom = Math.max(...[...boxes.values()].map((box) => box.bottom));

    edges.forEach((edge, i) => {
      const start = boxes.get(edge.start);
      const end = boxes.get(edge.end);
      const x1 = start.left + start.width * edge.startPort;
      const x2 = end.left + end.width * edge.endPort;
      const [y1, y2, lane] =
        edge.side === "top"
          ? [top, top, top - above.centres[edge.lane]]
          : [start.bottom, end.bottom, bottom + below.centres[edge.lane]];
      lines.append(
        svgElement("path", {
          d: `M${x1} ${y1} V${lane} H${x2} V${y2}`,
          "marker-end": `url(#${arrow})`,
        }),
      );
      labels[i].style.left = `${x1 + (x2 - x1) / 2}px`;
      labels[i].style.top = `${lane}px`;
    });

    if (diagram.initial) {
      const first = boxes.get(diagram.initial);
      const y = top + INITIAL_Y;
      lines.append(
        svgElement("circle", { class: "initial", cx: INITIAL_DOT, cy: y, r: INITIAL_DOT }),
      );
      lines.append(
        svgElement("path", {
          d: `M${INITIAL_DOT * 2} ${y} H${first.left}`,
          "marker-end": `url(#${arrow})`,
        }),
      );
    }

    lines.setAttribute("width", row.offsetWidth);
    lines.setAttribute("height", row.offsetHeight);
    lines.setAttribute("viewBox", `0 0 ${row.offsetWidth} ${row.offsetHeight}`);
  };

  const blocks = machines.map(machineBlock);

  const drawing = svgElement("svg", { id: "manual-diagram", class: "state-diagram" });
  const style = svgElement("style");
  style.textContent = css;
  const frame = svgElement("foreignObject", { x: 0, y: 0 });
  frame.append(element("div", "machines", blocks.map(({ block }) => block)));
  drawing.append(style, frame);
  const size = (width, height) =>
    [drawing, frame].forEach((node) => {
      node.setAttribute("width", width);
      node.setAttribute("height", height);
    });
  size(UNBOUNDED, UNBOUNDED);
  document.querySelector("pre.mermaid").replaceWith(drawing);
  await document.fonts.ready;
  blocks.forEach(layOut);

  // Fix every card and label at the size measured here, so a browser that breaks
  // their text a little differently cannot move them off the lines drawn to them.
  blocks.flatMap(({ cards, labels }) => [...cards, ...labels]).forEach((box) => {
    box.style.width = `${box.offsetWidth}px`;
    box.style.height = `${box.offsetHeight}px`;
  });

  const all = frame.firstElementChild;
  const width = all.offsetWidth;
  const height = all.offsetHeight;
  size(width, height);
  drawing.setAttribute("viewBox", `0 0 ${width} ${height}`);
  return new XMLSerializer().serializeToString(drawing);
};
