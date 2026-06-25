function fillDemo(email, pw) {
  document.getElementById('loginEmail').value = email;
  document.getElementById('loginPassword').value = pw;
  doLogin();
}

async function doLogin() {
  const email = document.getElementById('loginEmail').value;
  const pw = document.getElementById('loginPassword').value;
  const errEl = document.getElementById('loginError');
  errEl.classList.remove('show');

  try {
    const res = await apiPost('/auth/login', { email, password: pw }, false);
    if (!res.ok) { errEl.classList.add('show'); return; }
    const data = await res.json();

    session.user = data.user;
    session.apiKey = data.api_key;

    if (data.user.role === 'admin') {
      const adminRes = await apiPost('/auth/admin/login', { email, password: pw }, false);
      if (!adminRes.ok) { errEl.classList.add('show'); return; }
      const adminData = await adminRes.json();
      session.adminToken = adminData.token;
    }

    enterApp();
  } catch (e) {
    errEl.classList.add('show');
  }
}

async function doRegister() {
  const name = document.getElementById('regName').value;
  const company = document.getElementById('regCompany').value;
  const email = document.getElementById('regEmail').value;
  const pw = document.getElementById('regPassword').value;
  const errEl = document.getElementById('registerError');
  errEl.classList.remove('show');

  if (!name || !email || !pw) {
    errEl.textContent = 'Please fill all required fields';
    errEl.classList.add('show'); return;
  }

  const res = await apiPost('/auth/register', { name, company, email, password: pw }, false);
  const data = await res.json();

  if (!res.ok) {
    errEl.textContent = data.error || 'Registration failed';
    errEl.classList.add('show'); return;
  }

  toast('Account created! Logging you in…', 'success');
  session.user = data.user;
  session.apiKey = data.api_key;
  enterApp();
}

function doLogout() {
  session = { user: null, apiKey: null, adminToken: null };
  showScreen('landing');
}
