const API_BASE_URL = "http://127.0.0.1:5000";

async function loadStudents() {
    const container = document.querySelector("#students");
    if (!container) {
        return;
    }

    try {
        const response = await fetch(`${API_BASE_URL}/students`);
        const students = await response.json();
        container.innerHTML = students
            .map(
                (student) => `
                <article class="student">
                    <div>
                        <strong>${student.full_name}</strong><br>
                        <span class="badge">${student.group}</span>
                        <span>${student.course} курс</span>
                    </div>
                </article>
            `,
            )
            .join("");
    } catch (error) {
        container.textContent = `Не удалось загрузить студентов: ${error}`;
    }
}

document.addEventListener("DOMContentLoaded", loadStudents);
