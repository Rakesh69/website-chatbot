(function () {
  var script = document.currentScript;
  if (!script) return;
  var key = script.getAttribute("data-site");
  if (!key) return;

  var origin = new URL(script.src).origin;
  var frame = document.createElement("iframe");
  frame.id = "website-chatbot-frame";
  frame.title = "Site chat";
  frame.src = origin + "/embed/" + encodeURIComponent(key);
  frame.setAttribute("allowtransparency", "true");
  frame.style.cssText = [
    "position:fixed",
    "bottom:16px",
    "right:16px",
    "width:76px",
    "height:76px",
    "border:0",
    "z-index:2147483000",
    "background:transparent",
    "color-scheme:normal",
  ].join(";");

  window.addEventListener("message", function (event) {
    if (event.origin !== origin) return;
    var data = event.data;
    if (!data || data.source !== "website-chatbot" || data.type !== "resize") return;
    frame.style.width = data.open ? "380px" : "76px";
    frame.style.height = data.open ? "560px" : "76px";
  });

  function mount() {
    if (!document.getElementById("website-chatbot-frame")) document.body.appendChild(frame);
  }

  // The snippet may sit in <head>, where <body> does not exist yet.
  if (document.body) mount();
  else document.addEventListener("DOMContentLoaded", mount);
})();
