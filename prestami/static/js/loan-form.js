/*
  loan-form.js - makes the "New loan" form smart.

  1. Shows only the fields of the chosen category (object or money).
  2. Shows the friend menu OR the free name box.
  3. Shows a preview of the photo as soon as it is taken.
  4. Checks the fields before sending, so mistakes appear immediately.
     (The server checks everything again anyway.)
*/

const form = document.getElementById("loan-form");

// --- 1. Object or money ---------------------------------------------------

function showCategoryFields() {
  const category = form.querySelector("input[name=category]:checked").value;
  form.querySelectorAll(".category-fields").forEach(function (group) {
    group.hidden = group.dataset.category !== category;
  });
}

// --- 2. Friend or free name -------------------------------------------------

function showBorrowerInput() {
  const type = form.querySelector("input[name=borrower_type]:checked").value;
  form.querySelectorAll(".borrower-input").forEach(function (box) {
    box.hidden = box.dataset.borrower !== type;
  });
}

form.addEventListener("change", function (event) {
  if (event.target.name === "category") {
    showCategoryFields();
  }
  if (event.target.name === "borrower_type") {
    showBorrowerInput();
  }
});

showCategoryFields();
showBorrowerInput();

// --- 3. Photo preview -------------------------------------------------------

const photoInput = document.getElementById("photo");
const photoPreview = document.getElementById("photo-preview");
const photoDrop = document.getElementById("photo-drop");

photoInput.addEventListener("change", function () {
  const file = photoInput.files[0];
  if (!file) {
    return;
  }
  // The browser can show the chosen file before it is uploaded.
  photoPreview.src = URL.createObjectURL(file);
  photoPreview.hidden = false;
  photoDrop.classList.add("has-photo");
});

// --- 4. Check before sending ----------------------------------------------

/* Show an error message under a field (or remove it with message = ""). */
function setFieldError(input, message) {
  const field = input.closest(".field");
  let error = field.querySelector(".field-error");
  if (!error) {
    error = document.createElement("p");
    error.className = "field-error";
    field.appendChild(error);
  }
  error.textContent = message;
  error.hidden = message === "";
  field.classList.toggle("has-error", message !== "");
}

/* Same rules as validate_loan_form() in loans.py. Returns true if all good. */
function checkForm() {
  // form.elements["title"] and not form.title: form.title is the form's own
  // tooltip attribute, a classic JavaScript trap.
  const fields = form.elements;
  let firstWrong = null;
  const category = form.querySelector("input[name=category]:checked").value;
  const borrowerType = form.querySelector("input[name=borrower_type]:checked").value;

  const rules = [];
  if (category === "object") {
    rules.push([fields["title"], fields["title"].value.trim() === "" ? "What did you lend?" : ""]);
    const quantity = Number(fields["quantity"].value || "1");
    rules.push([fields["quantity"],
      !Number.isInteger(quantity) || quantity < 1 ? "The quantity must be at least 1."
        : quantity > 999 ? "The quantity can be at most 999." : ""]);
  } else {
    const amount = fields["amount"].value.replace("€", "").trim().replace(",", ".");
    const valid = /^\d+(\.\d{1,2})?$/.test(amount) && Number(amount) > 0
      && Number(amount) <= 1000000;  // same limit as the server
    rules.push([fields["amount"], valid ? "" : "Write a valid amount, like 12.50"]);
  }
  if (borrowerType === "name") {
    rules.push([fields["borrower_name"], fields["borrower_name"].value.trim() === "" ? "Who has it?" : ""]);
  }

  rules.forEach(function ([input, message]) {
    setFieldError(input, message);
    if (message && !firstWrong) {
      firstWrong = input;
    }
  });

  if (firstWrong) {
    firstWrong.focus();
    return false;
  }
  return true;
}

form.addEventListener("submit", function (event) {
  if (!checkForm()) {
    event.preventDefault();
    return;
  }
  // Removing the background takes a few seconds: tell the user.
  const button = document.getElementById("save-button");
  button.disabled = true;
  button.classList.add("is-loading");
  button.textContent = photoInput.files.length ? "Cutting out your photo…" : "Saving…";
});
