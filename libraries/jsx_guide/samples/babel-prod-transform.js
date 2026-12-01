import { jsx as _jsx, jsxs as _jsxs } from "react/jsx-runtime";
export function Card({
  title,
  items,
  ...rest
}) {
  return /*#__PURE__*/_jsxs("section", {
    ...rest,
    className: "card",
    children: [/*#__PURE__*/_jsx("h2", {
      children: title
    }), /*#__PURE__*/_jsx("ul", {
      children: items.map(it => /*#__PURE__*/_jsx("li", {
        children: it.label
      }, it.id))
    }), /*#__PURE__*/_jsxs("p", {
      children: ["text", " ", 42, " ", null, " ", false, " ", undefined]
    })]
  });
}