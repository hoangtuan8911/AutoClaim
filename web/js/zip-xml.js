export async function loadZip(bytes) {
  const JSZip = window.JSZip;
  if (!JSZip) throw new Error("Thiếu JSZip.");
  return JSZip.loadAsync(bytes);
}

export function xmlDoc(text) {
  return new DOMParser().parseFromString(text, "application/xml");
}

export function xmlText(node) {
  return new XMLSerializer().serializeToString(node);
}

export function localName(node) {
  return node.localName || node.nodeName.split(":").pop();
}

export function childrenByName(node, name) {
  return [...node.childNodes].filter((child) => child.nodeType === 1 && localName(child) === name);
}

export function allByName(node, name) {
  return [...node.getElementsByTagName("*")].filter((child) => localName(child) === name);
}
