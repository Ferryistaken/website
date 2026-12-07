const MONTHS = [
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December",
];
const MONTHS_SHORT = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

function parseDate(value) {
  if (value instanceof Date && !Number.isNaN(value.getTime())) return value;
  if (value == null || value === "") return null;
  let raw = String(value).trim();
  raw = raw.replace(/[\u201c\u201d\u2018\u2019"]/g, "");
  const parsed = new Date(raw);
  if (!Number.isNaN(parsed.getTime())) return parsed;
  return null;
}

function dateFromFilename(filePath) {
  const base = filePath.split("/").pop();
  const match = base.match(/^(\d{4})-(\d{2})-(\d{2})-/);
  if (!match) return null;
  return new Date(Date.UTC(Number(match[1]), Number(match[2]) - 1, Number(match[3])));
}

function pad(n) {
  return String(n).padStart(2, "0");
}

function postDate(value) {
  const dt = parseDate(value);
  if (!dt) return "";
  return `${MONTHS[dt.getUTCMonth()]} ${pad(dt.getUTCDate())}, ${dt.getUTCFullYear()}`;
}

function blogDate(value) {
  const dt = parseDate(value);
  if (!dt) return "";
  return `${dt.getUTCFullYear()}-${pad(dt.getUTCMonth() + 1)}-${pad(dt.getUTCDate())} ${pad(dt.getUTCHours())}:${pad(dt.getUTCMinutes())}`;
}

function tagDate(value) {
  const dt = parseDate(value);
  if (!dt) return "";
  return `${MONTHS_SHORT[dt.getUTCMonth()]} ${pad(dt.getUTCDate())}`;
}

function xmlDate(value) {
  const dt = parseDate(value);
  if (!dt) return "";
  return dt.toISOString().replace(/\.\d{3}Z$/, "+00:00");
}

module.exports = { parseDate, dateFromFilename, postDate, blogDate, tagDate, xmlDate };
