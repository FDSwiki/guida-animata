/*
  friends.js - interactivity of the Friends page.

  1. The search box hides the people whose name does not match.
  2. The Add / Friends buttons call the server with fetch() and move
     the person between the two lists, without reloading the page.
     Removing asks for a second tap ("Remove?") to avoid accidents.
*/

const searchInput = document.getElementById("friend-search");
const friendsList = document.getElementById("friends-list");
const othersList = document.getElementById("others-list");
const searchEmpty = document.getElementById("search-empty");

// --- 1. Live search -------------------------------------------------------

searchInput.addEventListener("input", function () {
  const text = searchInput.value.trim().toLowerCase();
  let visibleCount = 0;

  document.querySelectorAll(".person").forEach(function (row) {
    const matches = row.dataset.name.includes(text);
    row.hidden = !matches;
    if (matches) {
      visibleCount++;
    }
  });

  searchEmpty.hidden = visibleCount > 0;
});

// --- 2. Add / remove friend -----------------------------------------------

// One listener on the whole page: it works for every button, even moved ones.
document.addEventListener("click", async function (event) {
  const button = event.target.closest("button[data-user-id]");
  if (!button) {
    return;
  }

  const isFriend = button.dataset.isFriend === "true";

  // Removing a friend needs a second tap, so it never happens by mistake.
  if (isFriend && !button.classList.contains("is-confirming")) {
    button.classList.add("is-confirming");
    button.textContent = "Remove?";
    setTimeout(function () {
      if (button.classList.contains("is-confirming")) {
        button.classList.remove("is-confirming");
        button.textContent = "Friends";
      }
    }, 3000);
    return;
  }
  button.classList.remove("is-confirming");

  const action = isFriend ? "remove" : "add";
  button.disabled = true;

  try {
    const response = await fetch("/friends/" + button.dataset.userId + "/" + action, {
      method: "POST",
    });
    if (!response.ok) {
      throw new Error("Server answered " + response.status);
    }
    const result = await response.json();
    updateButton(button, result.is_friend);
    moveRow(button.closest(".person"), result.is_friend);
  } catch (error) {
    button.classList.add("shake");
    setTimeout(function () { button.classList.remove("shake"); }, 400);
  } finally {
    button.disabled = false;
  }
});

/* Change the look and the label of a button after the server answered. */
function updateButton(button, isFriend) {
  const name = button.closest(".person").querySelector(".person-name").textContent;
  button.dataset.isFriend = isFriend ? "true" : "false";
  button.textContent = isFriend ? "Friends" : "Add";
  button.setAttribute("aria-label", (isFriend ? "Remove " : "Add ") + name);
  button.classList.toggle("is-friend", isFriend);
  button.classList.toggle("button-primary", !isFriend);
}

/* Move a person to the right list, keeping the list in alphabetical order. */
function moveRow(row, isFriend) {
  const targetList = isFriend ? friendsList : othersList;
  const next = Array.from(targetList.children).find(function (other) {
    return other.dataset.name > row.dataset.name;
  });
  targetList.insertBefore(row, next || null);
  row.classList.add("pop-in");

  // Show the "empty list" sentences only when their list is empty.
  document.getElementById("friends-empty").hidden = friendsList.children.length > 0;
  document.getElementById("others-empty").hidden = othersList.children.length > 0;
}
