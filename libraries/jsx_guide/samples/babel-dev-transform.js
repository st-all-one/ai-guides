var _jsxFileName = "/tmp/jsx-lab/src/sample.jsx";
import { jsxDEV as _jsxDEV } from "react/jsx-dev-runtime";
export function Card({
  title,
  items,
  ...rest
}) {
  return /*#__PURE__*/_jsxDEV("section", {
    ...rest,
    className: "card",
    children: [/*#__PURE__*/_jsxDEV("h2", {
      children: title
    }, void 0, false, {
      fileName: _jsxFileName,
      lineNumber: 4,
      columnNumber: 7
    }, this), /*#__PURE__*/_jsxDEV("ul", {
      children: items.map(it => /*#__PURE__*/_jsxDEV("li", {
        children: it.label
      }, it.id, false, {
        fileName: _jsxFileName,
        lineNumber: 7,
        columnNumber: 11
      }, this))
    }, void 0, false, {
      fileName: _jsxFileName,
      lineNumber: 5,
      columnNumber: 7
    }, this), /*#__PURE__*/_jsxDEV("p", {
      children: ["text", " ", 42, " ", null, " ", false, " ", undefined]
    }, void 0, true, {
      fileName: _jsxFileName,
      lineNumber: 10,
      columnNumber: 7
    }, this)]
  }, void 0, true, {
    fileName: _jsxFileName,
    lineNumber: 3,
    columnNumber: 5
  }, this);
}