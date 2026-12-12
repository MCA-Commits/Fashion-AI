let personality = "";
let style = "";
let celebrity = "";

// Select cards
document.querySelectorAll(".card-container").forEach((container) => {
  container.querySelectorAll(".card").forEach((card) => {
    card.addEventListener("click", function () {
      container.querySelectorAll(".card").forEach((item) => {
        item.classList.remove("selected");
      });

      this.classList.add("selected");

      if (container.id === "personality") {
        personality = this.dataset.value;
      }

      if (container.id === "style") {
        style = this.dataset.value;
      }

      if (container.id === "celebrity") {
        celebrity = this.dataset.value;
      }
    });
  });
});

// Display selected fashion profile
function getStyle() {
  if (!personality || !style || !celebrity) {
    alert("Please select one picture from each section!");
    return;
  }

  const result = document.getElementById("result");

  result.style.display = "block";

  result.innerHTML = `
        <h2>Your Fashion Profile</h2>

        <p><b>Personality:</b> ${personality}</p>

        <p><b>Fashion Style:</b> ${style}</p>

        <p><b>Celebrity Inspiration:</b> ${celebrity}</p>

        <h3>Your selections are saved!</h3>

        <p>Your personalized outfit recommendations
        will be displayed here.</p>
    `;

  result.scrollIntoView({ behavior: "smooth" });
}
