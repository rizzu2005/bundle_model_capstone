import { useLayoutEffect, useRef } from "react";

export function nearestChartPoint(event, points) {
  const matrix = event.currentTarget.getScreenCTM();
  if (!matrix) return null;
  const touch = (event.pointerType || event.nativeEvent?.pointerType) === "touch";
  let distance = touch ? 24 : 16;
  let nearest = null;
  for (const point of points) {
    const screen = new DOMPoint(point.x, point.y).matrixTransform(matrix);
    const candidate = Math.hypot(event.clientX - screen.x, event.clientY - screen.y);
    if (candidate < distance) {
      distance = candidate;
      nearest = point;
    }
  }
  return nearest;
}

export default function ChartTooltip({ heading, source, label, value, format, x, y, anchorElement, pointer }) {
  const tooltip = useRef(null);
  useLayoutEffect(() => {
    const element = tooltip.current;
    const plot = element.parentElement;
    function position() {
      const bounds = plot.getBoundingClientRect();
      const svg = anchorElement ? null : plot.querySelector("svg")?.getScreenCTM();
      const point = svg && new DOMPoint(x, y).matrixTransform(svg);
      const anchor = anchorElement?.getBoundingClientRect() ?? (point && {
        left: point.x - 6, right: point.x + 6, top: point.y - 6, bottom: point.y + 6,
      });
      if (!anchor) return;
      const margin = 4;
      const gap = 12;
      const centerX = (anchor.left + anchor.right) / 2;
      const anchorY = point?.y ?? anchor.top;
      const visibleLeft = Math.max(margin, bounds.left);
      const visibleRight = Math.min(window.innerWidth - margin, bounds.right);
      element.style.maxWidth = `${Math.max(0, Math.min(180, visibleRight - visibleLeft))}px`;
      const half = element.offsetWidth / 2;
      const height = element.offsetHeight;
      const lowerLimit = window.innerHeight - margin - height;
      const above = Math.min(anchor.top, pointer?.y ?? anchor.top) - gap - height;
      const below = Math.max(anchor.bottom, pointer?.y ?? anchor.bottom) + gap;
      const vertical = anchorY <= (bounds.top + bounds.bottom) / 2 ? [below, above] : [above, below];
      let top = vertical.find((offset) => offset >= margin && offset <= lowerLimit);
      let left = Math.min(Math.max(centerX, visibleLeft + half), visibleRight - half);
      if (top === undefined && lowerLimit >= margin) {
        const right = Math.max(anchor.right, pointer?.x ?? anchor.right) + gap + half;
        const leftSide = Math.min(anchor.left, pointer?.x ?? anchor.left) - gap - half;
        const side = centerX <= window.innerWidth / 2 ? [right, leftSide] : [leftSide, right];
        const offset = side.find((position) => position >= margin + half && position <= window.innerWidth - margin - half);
        if (offset !== undefined) {
          left = offset;
          top = Math.min(Math.max(anchorY - height / 2, margin), lowerLimit);
        }
      }
      element.style.visibility = top !== undefined && anchor.bottom > 0 && anchor.top < window.innerHeight
        && centerX >= visibleLeft && centerX <= visibleRight ? "visible" : "hidden";
      element.style.left = `${left}px`;
      element.style.top = `${top ?? 0}px`;
    }
    position();
    window.addEventListener("resize", position);
    window.addEventListener("scroll", position, true);
    return () => {
      window.removeEventListener("resize", position);
      window.removeEventListener("scroll", position, true);
    };
  }, [x, y, anchorElement, pointer, heading, source, label, value]);

  return <div className="historical-chart__tooltip" role="status" ref={tooltip}>
    <strong>{heading}</strong>
    {source && <span>{source}</span>}
    <span>{label}: {format(value)}</span>
  </div>;
}

