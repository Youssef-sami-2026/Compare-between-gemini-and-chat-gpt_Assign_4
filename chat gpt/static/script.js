window.addEventListener("DOMContentLoaded", () => {

    const today = new Date()
        .toISOString()
        .split("T")[0];

    document
        .getElementById("date")
        .setAttribute("min", today);
});


const form = document.getElementById("bookingForm");

form.addEventListener("submit", async (e) => {

    e.preventDefault();

    const patient = document.getElementById("patient").value;
    const doctor = document.getElementById("doctor").value;
    const date = document.getElementById("date").value;
    const time = document.getElementById("time").value;

    const response = await fetch("/bookings", {

        method: "POST",

        headers: {
            "Content-Type": "application/json"
        },

        body: JSON.stringify({
            patient,
            doctor,
            date,
            time
        })
    });

    const result = await response.json();

    showMessage(
        result.message,
        result.success
    );

    if (result.success) {
        form.reset();
        loadAppointments();
    }
});


function showMessage(message, success) {

    const box = document.getElementById("message");

    box.innerText = message;

    box.className = success
        ? "success"
        : "error";
}


async function loadAppointments() {

    const response =
        await fetch("/appointments");

    const data =
        await response.json();

    const table =
        document.getElementById(
            "appointmentsTable"
        );

    table.innerHTML = "";

    data.forEach(item => {

        table.innerHTML += `
            <tr>
                <td>${item.id}</td>
                <td>${item.patient}</td>
                <td>${item.doctor}</td>
                <td>${item.date}</td>
                <td>${item.time}</td>
                <td>${item.status}</td>
            </tr>
        `;
    });
}

loadAppointments();