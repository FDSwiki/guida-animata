/*
  return-loan.js - the "Mark as returned" button on a loan page.

  It asks the server to close the loan with fetch() (no page reload),
  then stamps the paper with a big "Returned" stamp.
*/

const returnButton = document.getElementById("return-button");

if (returnButton) {
  returnButton.addEventListener("click", async function () {
    const loan = document.getElementById("loan");
    const errorMessage = document.getElementById("return-error");
    returnButton.disabled = true;
    errorMessage.hidden = true;

    try {
      const response = await fetch("/loans/" + loan.dataset.loanId + "/return", {
        method: "POST",
        headers: { "Accept": "application/json" },
      });
      // Trust the answer only if the server really says ok: true.
      const result = await response.json();
      if (!response.ok || !result.ok) {
        throw new Error("Server answered " + response.status);
      }

      // Success: hide the button and the status, show the stamp.
      loan.classList.add("is-returned", "just-returned");
      document.getElementById("loan-status").hidden = true;
      document.getElementById("returned-stamp").hidden = false;
      returnButton.hidden = true;
    } catch (error) {
      errorMessage.hidden = false;
      returnButton.disabled = false;
    }
  });
}
