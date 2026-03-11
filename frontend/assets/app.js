const employeeForm = document.getElementById('employee-form');
const attendanceForm = document.getElementById('attendance-form');
const employeeList = document.getElementById('employee-list');
const attendanceList = document.getElementById('attendance-list');
const employeeFeedback = document.getElementById('employee-feedback');
const attendanceFeedback = document.getElementById('attendance-feedback');
const attendanceEmployeeSelect = document.getElementById('attendance-employee');
const employeeState = document.getElementById('employees-state');
const attendanceState = document.getElementById('attendance-state');
const filterAttendanceBtn = document.getElementById('filter-attendance');
const clearFilterBtn = document.getElementById('clear-filter');
const attendanceFilterDate = document.getElementById('attendance-filter-date');

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || 'Something went wrong');
  }
  return data;
}

function setFeedback(el, message, isError = false) {
  el.textContent = message;
  el.style.color = isError ? '#b91c1c' : '#166534';
}

function renderEmployees(employees) {
  employeeList.innerHTML = '';
  attendanceEmployeeSelect.innerHTML = '<option value="">Select Employee</option>';

  if (employees.length === 0) {
    employeeState.textContent = 'No employees yet. Add your first employee.';
    return;
  }

  employeeState.textContent = '';

  employees.forEach((employee) => {
    const li = document.createElement('li');
    li.innerHTML = `
      <div>
        <strong>${employee.full_name}</strong><br />
        <small>${employee.employee_id} • ${employee.email} • ${employee.department}</small>
      </div>
      <button class="secondary" data-delete="${employee.employee_id}">Delete</button>
    `;
    employeeList.appendChild(li);

    const option = document.createElement('option');
    option.value = employee.employee_id;
    option.textContent = `${employee.full_name} (${employee.employee_id})`;
    attendanceEmployeeSelect.appendChild(option);
  });
}

function renderAttendance(records) {
  attendanceList.innerHTML = '';
  if (records.length === 0) {
    attendanceState.textContent = 'No attendance records found.';
    return;
  }

  attendanceState.textContent = '';
  records.forEach((record) => {
    const li = document.createElement('li');
    li.innerHTML = `
      <div>
        <strong>${record.employee_id}</strong><br />
        <small>${record.attendance_date}</small>
      </div>
      <span class="badge ${record.status.toLowerCase()}">${record.status}</span>
    `;
    attendanceList.appendChild(li);
  });
}

async function loadEmployees() {
  employeeState.textContent = 'Loading employees...';
  const employees = await api('/api/employees');
  renderEmployees(employees);
}

async function loadAttendance(filterDate) {
  attendanceState.textContent = 'Loading attendance...';
  const query = filterDate ? `?attendance_date=${encodeURIComponent(filterDate)}` : '';
  const attendance = await api(`/api/attendance${query}`);
  renderAttendance(attendance);
}

employeeForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  const formData = new FormData(employeeForm);
  const payload = Object.fromEntries(formData.entries());

  try {
    await api('/api/employees', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    setFeedback(employeeFeedback, 'Employee added successfully.');
    employeeForm.reset();
    await loadEmployees();
  } catch (error) {
    setFeedback(employeeFeedback, error.message, true);
  }
});

employeeList.addEventListener('click', async (event) => {
  const target = event.target;
  if (target.dataset.delete) {
    try {
      await api(`/api/employees/${target.dataset.delete}`, { method: 'DELETE' });
      setFeedback(employeeFeedback, 'Employee deleted successfully.');
      await loadEmployees();
      await loadAttendance();
    } catch (error) {
      setFeedback(employeeFeedback, error.message, true);
    }
  }
});

attendanceForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  const formData = new FormData(attendanceForm);
  const payload = Object.fromEntries(formData.entries());

  try {
    await api('/api/attendance', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    setFeedback(attendanceFeedback, 'Attendance marked successfully.');
    attendanceForm.reset();
    await loadAttendance(attendanceFilterDate.value || undefined);
  } catch (error) {
    setFeedback(attendanceFeedback, error.message, true);
  }
});

filterAttendanceBtn.addEventListener('click', async () => {
  try {
    await loadAttendance(attendanceFilterDate.value || undefined);
  } catch (error) {
    setFeedback(attendanceFeedback, error.message, true);
  }
});

clearFilterBtn.addEventListener('click', async () => {
  attendanceFilterDate.value = '';
  await loadAttendance();
});

(async function init() {
  try {
    await Promise.all([loadEmployees(), loadAttendance()]);
  } catch (error) {
    employeeState.textContent = 'Failed to load data.';
    attendanceState.textContent = 'Failed to load data.';
    setFeedback(employeeFeedback, error.message, true);
  }
})();
