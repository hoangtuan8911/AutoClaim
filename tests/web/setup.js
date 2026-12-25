import { JSDOM } from "jsdom";
import JSZip from "jszip";

const dom = new JSDOM("<!DOCTYPE html><html><body></body></html>");
globalThis.window = dom.window;
globalThis.document = dom.window.document;
globalThis.DOMParser = dom.window.DOMParser;
globalThis.XMLSerializer = dom.window.XMLSerializer;
globalThis.JSZip = JSZip;
globalThis.window.JSZip = JSZip;
