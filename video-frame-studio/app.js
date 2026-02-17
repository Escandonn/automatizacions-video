const frame = document.querySelector(".cinema-frame");

document.addEventListener("keydown", (e) => {
    if (e.key === "1") {
        frame.className = "cinema-frame";
    }
    if (e.key === "2") {
        frame.className = "cinema-frame neon-frame";
    }
});