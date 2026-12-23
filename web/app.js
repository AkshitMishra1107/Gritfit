if (/GritfitLocal/.test(navigator.userAgent))
  import("./app-v4.js").catch((error) => {
    document.getElementById("app").textContent =
      "Gritfit could not start. " + error.message;
  });
else import("./app-legacy.js");
