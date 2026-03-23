document.addEventListener("DOMContentLoaded", function () {

    const form = document.getElementById("forgotPasswordForm");

    form.addEventListener("submit", function (e) {
        e.preventDefault();  // stop page reload

        const email = document.getElementById("email").value;

        fetch("/forgot_password", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                email: email
            })
        })
        .then(response => response.json())
        .then(data => {

            const message = document.getElementById("message");

            if (data.success) {
                message.style.color = "green";
                message.innerText = data.message;

                // redirect to OTP page
                setTimeout(() => {
                    window.location.href = "/verify_otp";
                }, 2000);

            } else {
                message.style.color = "red";
                message.innerText = data.message;
            }

        })
        .catch(error => {
            console.error("Error:", error);
        });

    });

});