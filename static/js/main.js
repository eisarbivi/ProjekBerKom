// DOM Elements
var uploadArea = document.getElementById('uploadArea');
var fileInput = document.getElementById('fileInput');
var loading = document.getElementById('loading');
var uploadSection = document.getElementById('uploadSection');
var resultsSection = document.getElementById('resultsSection');
var sidebar = document.getElementById('sidebar');
var menuToggle = document.getElementById('menuToggle');
var sidebarClose = document.getElementById('sidebarClose');
var sidebarOverlay = document.getElementById('sidebarOverlay');
var historyList = document.getElementById('historyList');
var themeToggle = document.getElementById('themeToggle');
var themeIcon = themeToggle ? themeToggle.querySelector('.theme-icon') : null;
var downloadBtn = document.getElementById('downloadBtn');

var downloadChooser = document.getElementById('downloadChooser');
var downloadChooserClose = document.getElementById('downloadChooserClose');
var downloadAsXlsx = document.getElementById('downloadAsXlsx');
var downloadAsCsv = document.getElementById('downloadAsCsv');

var participantModal = document.getElementById('participantModal');
var participantModalClose = document.getElementById('participantModalClose');
var pmName = document.getElementById('pmName');
var pmStatus = document.getElementById('pmStatus');
var pmGender = document.getElementById('pmGender');
var pmHeight = document.getElementById('pmHeight');
var pmWeight = document.getElementById('pmWeight');
var pmHealth = document.getElementById('pmHealth');
var pmDob = document.getElementById('pmDob');
var pmAvatar = document.getElementById('pmAvatar');

var downloadTemplateBtn = document.getElementById('downloadTemplateBtn');
var tryDummyBtn = document.getElementById('tryDummyBtn');

var confirmModal = document.getElementById('confirmModal');
var confirmMessage = document.getElementById('confirmMessage');
var confirmYes = document.getElementById('confirmYes');
var confirmNo = document.getElementById('confirmNo');

var historyClearBtn = document.getElementById('historyClearBtn');
var historyClearBtnBottom = document.getElementById('historyClearBtnBottom');

var cookieBanner = document.getElementById('cookieBanner');
var cookieAccept = document.getElementById('cookieAccept');
var cookieDecline = document.getElementById('cookieDecline');

var HISTORY_KEY = 'upload_history';

// Guard against missing elements
function safe(fn) { try { fn(); } catch(e) {} }

document.addEventListener('DOMContentLoaded', function() {
    safe(initTheme);
    safe(setupEventListeners);
    safe(initCookieConsent);
});

function setupEventListeners() {
    if (themeToggle) themeToggle.addEventListener('click', toggleTheme);
    if (menuToggle) menuToggle.addEventListener('click', openSidebar);
    if (sidebarClose) sidebarClose.addEventListener('click', closeSidebar);
    if (sidebarOverlay) sidebarOverlay.addEventListener('click', closeSidebar);

    if (fileInput) fileInput.addEventListener('change', handleFileSelect);
    if (uploadArea) {
        uploadArea.addEventListener('click', function(e) {
            if (!fileInput) return;
            // Only trigger when clicking the empty area (not the label/button/input inside)
            if (e.target === uploadArea || e.target === uploadArea.parentElement) {
                fileInput.click();
            }
        });
        uploadArea.addEventListener('dragover', handleDragOver);
        uploadArea.addEventListener('dragleave', handleDragLeave);
        uploadArea.addEventListener('drop', handleDrop);
    }

    if (downloadBtn) downloadBtn.addEventListener('click', openDownloadChooser);
    if (downloadChooserClose) downloadChooserClose.addEventListener('click', closeDownloadChooser);
    if (downloadChooser) downloadChooser.addEventListener('click', function(e) {
        if (e.target === downloadChooser || e.target.classList.contains('download-chooser__backdrop')) {
            closeDownloadChooser();
        }
    });
    if (downloadAsXlsx) downloadAsXlsx.addEventListener('click', function() { downloadResults('xlsx'); });
    if (downloadAsCsv) downloadAsCsv.addEventListener('click', function() { downloadResults('csv'); });

    if (participantModalClose) participantModalClose.addEventListener('click', closeParticipantModal);
    if (participantModal) participantModal.addEventListener('click', function(e) {
        if (e.target === participantModal || e.target.classList.contains('participant-modal__backdrop')) {
            closeParticipantModal();
        }
    });
    if (downloadTemplateBtn) downloadTemplateBtn.addEventListener('click', function(){ downloadTemplate('xlsx'); });
    if (tryDummyBtn) tryDummyBtn.addEventListener('click', useDummy);
    if (historyClearBtn) historyClearBtn.addEventListener('click', clearHistoryAll);
    if (historyClearBtnBottom) historyClearBtnBottom.addEventListener('click', clearHistoryAll);
}

// Minimal implementations needed for run
var THEME_KEY = 'theme';
var mediaQuery = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;

function initTheme() {
    var stored = localStorage.getItem(THEME_KEY);
    var systemDark = mediaQuery && mediaQuery.matches;
    var theme = stored || (systemDark ? 'dark' : 'light');
    applyTheme(theme);

    if (mediaQuery) {
        // live update when system theme changes, unless user set a manual override
        var mqHandler = function(e) {
            if (localStorage.getItem(THEME_KEY)) return; // keep manual choice
            applyTheme(e.matches ? 'dark' : 'light');
        };
        if (mediaQuery.addEventListener) {
            mediaQuery.addEventListener('change', mqHandler);
        } else if (mediaQuery.addListener) {
            mediaQuery.addListener(mqHandler); // Safari fallback
        }
    }
}

function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    if (themeIcon) themeIcon.textContent = theme === 'dark' ? '☀️' : '🌙';
}

function toggleTheme() {
    var current = document.documentElement.getAttribute('data-theme') || 'light';
    var next = current === 'dark' ? 'light' : 'dark';
    localStorage.setItem(THEME_KEY, next);
    applyTheme(next);
}

function openSidebar() {
    if (sidebar) sidebar.classList.add('open');
    if (sidebarOverlay) sidebarOverlay.classList.add('visible');

    // Inject "+ New Dataset" if missing
    var header = sidebar ? sidebar.querySelector('.sidebar-header') : null;
    if (header && !header.querySelector('.new-dataset-btn')) {
        var btn = document.createElement('button');
        btn.className = 'new-dataset-btn';
        btn.textContent = '+ New Dataset';
        btn.addEventListener('click', function(e) {
            e.stopPropagation();
            if (uploadSection && resultsSection) {
                resultsSection.style.display = 'none';
                uploadSection.style.display = 'flex';
            }
            closeSidebar();
        });
        var closeBtn = header.querySelector('#sidebarClose');
        if (closeBtn) {
            header.insertBefore(btn, closeBtn);
        } else {
            header.appendChild(btn);
        }
    }

    safe(loadHistory);
}

function closeSidebar() {
    if (sidebar) sidebar.classList.remove('open');
    if (sidebarOverlay) sidebarOverlay.classList.remove('visible');
}

// Get history from localStorage
function getLocalHistory() {
    try {
        var data = localStorage.getItem(HISTORY_KEY);
        return data ? JSON.parse(data) : [];
    } catch (e) {
        return [];
    }
}

// Save history to localStorage
function saveLocalHistory(history) {
    try {
        localStorage.setItem(HISTORY_KEY, JSON.stringify(history));
    } catch (e) {}
}

// Add item to history
function addToLocalHistory(item) {
    var history = getLocalHistory();
    // Prevent duplicates by saved_name
    history = history.filter(function(h) { return h.saved_name !== item.saved_name; });
    history.unshift(item); // newest first
    if (history.length > 20) history = history.slice(0, 20); // limit
    saveLocalHistory(history);
}

// Remove item from history
function removeFromLocalHistory(savedName) {
    var history = getLocalHistory();
    history = history.filter(function(h) { return h.saved_name !== savedName; });
    saveLocalHistory(history);
}

// Clear all history
function clearLocalHistory() {
    localStorage.removeItem(HISTORY_KEY);
}

// Load and render history from localStorage
function loadHistory() {
    var history = getLocalHistory();
    if (!historyList) return;

    if (history.length > 0) {
        var html = '';
        history.forEach(function(item) {
            html += '<div class="history-item" data-filename="' + item.saved_name + '" data-original="' + (item.original_name || '') + '">';
            html += '<button class="history-item-delete" data-filename="' + item.saved_name + '" title="Delete">🗑️</button>';
            html += '<div class="history-item-name">' + item.original_name + '</div>';
            html += '<div class="history-item-meta"><span>' + (item.count || '') + ' participants</span><span>' + item.timestamp + '</span></div>';
            html += '</div>';
        });
        historyList.innerHTML = html;

        // Bind click to reprocess
        var items = historyList.querySelectorAll('.history-item');
        items.forEach(function(el) {
            el.addEventListener('click', function(e) {
                if (e.target && e.target.classList.contains('history-item-delete')) return;
                var saved = el.getAttribute('data-filename');
                var original = el.getAttribute('data-original') || '';
                if (!saved) return;
                reprocessFileSession(saved, original);
            });
        });

        // Bind delete buttons
        var delBtns = historyList.querySelectorAll('.history-item-delete');
        delBtns.forEach(function(btn) {
            btn.addEventListener('click', function(e) {
                e.stopPropagation();
                var filename = btn.getAttribute('data-filename');
                if (!filename) return;
                deleteHistoryItem(filename);
            });
        });
    } else {
        historyList.innerHTML = '<p class="empty-history">No files uploaded yet</p>';
    }
}

// Delete single item (client-side)
function deleteHistoryItem(filename) {
    showConfirm('Delete this file from history?', function() {
        removeFromLocalHistory(filename);
        safe(loadHistory);
    });
}

// Clear all history (client-side)
function clearHistoryAll() {
    showConfirm('Remove all history?', function() {
        clearLocalHistory();
        safe(loadHistory);
    });
}

// Minimal implementations needed for run
var THEME_KEY = 'theme';
var mediaQuery = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;

function initTheme() {
    var stored = localStorage.getItem(THEME_KEY);
    var systemDark = mediaQuery && mediaQuery.matches;
    var theme = stored || (systemDark ? 'dark' : 'light');
    applyTheme(theme);

    if (mediaQuery) {
        // live update when system theme changes, unless user set a manual override
        var mqHandler = function(e) {
            if (localStorage.getItem(THEME_KEY)) return; // keep manual choice
            applyTheme(e.matches ? 'dark' : 'light');
        };
        if (mediaQuery.addEventListener) {
            mediaQuery.addEventListener('change', mqHandler);
        } else if (mediaQuery.addListener) {
            mediaQuery.addListener(mqHandler); // Safari fallback
        }
    }
}

function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    if (themeIcon) themeIcon.textContent = theme === 'dark' ? '☀️' : '🌙';
}

function toggleTheme() {
    var current = document.documentElement.getAttribute('data-theme') || 'light';
    var next = current === 'dark' ? 'light' : 'dark';
    localStorage.setItem(THEME_KEY, next);
    applyTheme(next);
}

function openSidebar() {
    if (sidebar) sidebar.classList.add('open');
    if (sidebarOverlay) sidebarOverlay.classList.add('visible');

    // Inject "+ New Dataset" if missing
    var header = sidebar ? sidebar.querySelector('.sidebar-header') : null;
    if (header && !header.querySelector('.new-dataset-btn')) {
        var btn = document.createElement('button');
        btn.className = 'new-dataset-btn';
        btn.textContent = '+ New Dataset';
        btn.addEventListener('click', function(e) {
            e.stopPropagation();
            if (uploadSection && resultsSection) {
                resultsSection.style.display = 'none';
                uploadSection.style.display = 'flex';
            }
            closeSidebar();
        });
        var closeBtn = header.querySelector('#sidebarClose');
        if (closeBtn) {
            header.insertBefore(btn, closeBtn);
        } else {
            header.appendChild(btn);
        }
    }

    safe(loadHistory);
}

function closeSidebar() {
    if (sidebar) sidebar.classList.remove('open');
    if (sidebarOverlay) sidebarOverlay.classList.remove('visible');
}

// Upload handling
function handleDragOver(e){ e.preventDefault(); if (uploadArea) uploadArea.classList.add('dragover'); }
function handleDragLeave(e){ e.preventDefault(); if (uploadArea) uploadArea.classList.remove('dragover'); }
function handleDrop(e){
    e.preventDefault();
    if (uploadArea) uploadArea.classList.remove('dragover');
    if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length>0) {
        processFile(e.dataTransfer.files[0]);
    }
}
function handleFileSelect(e){
    if (e.target.files.length>0) processFile(e.target.files[0]);
}

function showLoading(){ if (loading) loading.classList.add('visible'); }
function hideLoading(){ if (loading) loading.classList.remove('visible'); }

function processFile(file) {
    var ext = file.name.split('.').pop().toLowerCase();
    if (ext !== 'xlsx' && ext !== 'csv') { return; }
    showLoading();
    var formData = new FormData();
    formData.append('file', file);
    fetch('/upload', { method:'POST', body:formData })
      .then(function(r){ return r.json(); })
      .then(function(data){
          if (data.success) {
              // Save to localStorage history
              addToLocalHistory({
                  original_name: data.filename,
                  saved_name: data.saved_name,
                  count: data.count,
                  timestamp: data.timestamp
              });
              displayResults(data);
          } else {
              hideLoading();
              alert(data.error || 'Upload failed');
          }
      })
      .catch(function(err) {
        hideLoading();
        alert('Upload error');
      });
    if (fileInput) fileInput.value = '';
}

function displayResults(data) {
    var statsGrid = document.getElementById('statisticsGrid');
    var filenameEl = document.getElementById('currentFilename');
    if (filenameEl) filenameEl.textContent = data.filename || '';
    if (statsGrid && data.statistics) {
        var stats = data.statistics;
        var html = '';
        html += '<div class="stat-item"><div class="stat-value">' + stats.total + '</div><div class="stat-label">Total Participants</div></div>';
        html += '<div class="stat-item"><div class="stat-value">' + stats.status['Siswa SMA'] + '</div><div class="stat-label">High School Students</div></div>';
        html += '<div class="stat-item"><div class="stat-value">' + stats.status['Mahasiswa'] + '</div><div class="stat-label">College Students</div></div>';
        html += '<div class="stat-item"><div class="stat-value">' + stats.jenis_kelamin['laki-laki'] + '</div><div class="stat-label">Male</div></div>';
        html += '<div class="stat-item"><div class="stat-value">' + stats.jenis_kelamin['perempuan'] + '</div><div class="stat-label">Female</div></div>';
        html += '<div class="stat-item"><div class="stat-value">' + stats.tinggi_badan.avg + ' cm</div><div class="stat-label">Avg Height</div></div>';
        html += '<div class="stat-item"><div class="stat-value">' + stats.berat_badan.avg + ' kg</div><div class="stat-label">Avg Weight</div></div>';
        html += '<div class="stat-item"><div class="stat-value">' + stats.masalah_kesehatan['ada'] + '</div><div class="stat-label">With Health Issues</div></div>';
        statsGrid.innerHTML = html;
    }
    renderGroupResults('sma', data.hasil_alokasi['Siswa SMA']);
    renderGroupResults('mahasiswa', data.hasil_alokasi['Mahasiswa']);
    hideLoading();
    if (uploadSection) uploadSection.style.display = 'none';
    if (resultsSection) resultsSection.style.display = 'block';
}

function renderGroupResults(prefix, data) {
    var totalBadge = document.getElementById(prefix + 'TotalBadge');
    var aCount = document.getElementById(prefix + 'GroupACount');
    var bCount = document.getElementById(prefix + 'GroupBCount');
    var listA = document.getElementById(prefix + 'GroupA');
    var listB = document.getElementById(prefix + 'GroupB');
    if (totalBadge) totalBadge.textContent = data.total + ' participants';
    if (aCount) aCount.textContent = data.kelompok_A.length;
    if (bCount) bCount.textContent = data.kelompok_B.length;

    var htmlA = '';
    for (var i = 0; i < data.kelompok_A.length; i++) {
        var p = data.kelompok_A[i];
        htmlA += '<li class="participant-item" ' +
                 'data-inisial="' + (p.inisial || '') + '" ' +
                 'data-jenis="' + (p.jenis_kelamin || '') + '" ' +
                 'data-tinggi="' + (p.tinggi_badan || '') + '" ' +
                 'data-berat="' + (p.berat_badan || '') + '" ' +
                 'data-status="' + (p.status || '') + '" ' +
                 'data-kesehatan="' + (p.masalah_kesehatan || '') + '" ' +
                 'data-dob="' + (p.tanggal_lahir || '') + '">' +
                 '<span class="participant-name">' + p.inisial + '</span>' +
                 '</li>';
    }
    if (listA) listA.innerHTML = htmlA;

    var htmlB = '';
    for (var j = 0; j < data.kelompok_B.length; j++) {
        var q = data.kelompok_B[j];
        htmlB += '<li class="participant-item" ' +
                 'data-inisial="' + (q.inisial || '') + '" ' +
                 'data-jenis="' + (q.jenis_kelamin || '') + '" ' +
                 'data-tinggi="' + (q.tinggi_badan || '') + '" ' +
                 'data-berat="' + (q.berat_badan || '') + '" ' +
                 'data-status="' + (q.status || '') + '" ' +
                 'data-kesehatan="' + (q.masalah_kesehatan || '') + '" ' +
                 'data-dob="' + (q.tanggal_lahir || '') + '">' +
                 '<span class="participant-name">' + q.inisial + '</span>' +
                 '</li>';
    }
    if (listB) listB.innerHTML = htmlB;

    bindParticipantDetails('#' + prefix + 'GroupA');
    bindParticipantDetails('#' + prefix + 'GroupB');
}

function bindParticipantDetails(listSelector) {
    var list = document.querySelector(listSelector);
    if (!list) return;
    var items = list.querySelectorAll('.participant-item');
    items.forEach(function(item) {
        item.addEventListener('click', function() { openParticipantModal(item); });
        item.addEventListener('touchstart', function(){ openParticipantModal(item); }, { passive: true });
    });
}

function openParticipantModal(el) {
    if (!participantModal) return;
    if (pmName) pmName.textContent = el.getAttribute('data-inisial') || '-';
    if (pmStatus) pmStatus.textContent = el.getAttribute('data-status') || '-';
    if (pmGender) pmGender.textContent = el.getAttribute('data-jenis') || '-';
    if (pmHeight) pmHeight.textContent = (el.getAttribute('data-tinggi') || '-') + ' cm';
    if (pmWeight) pmWeight.textContent = (el.getAttribute('data-berat') || '-') + ' kg';
    if (pmHealth) pmHealth.textContent = el.getAttribute('data-kesehatan') || '-';
    if (pmDob) pmDob.textContent = el.getAttribute('data-dob') || '-';
    if (pmAvatar) pmAvatar.textContent = el.getAttribute('data-jenis') === 'perempuan' ? '👩' : '👨';
    participantModal.classList.add('active');
}

function closeParticipantModal() {
    if (participantModal) participantModal.classList.remove('active');
}

// Download chooser
function openDownloadChooser(){ if (downloadChooser) downloadChooser.classList.add('active'); }
function closeDownloadChooser(){ if (downloadChooser) downloadChooser.classList.remove('active'); }

// Themed confirm helper
function showConfirm(message, onConfirm) {
    if (!confirmModal) { if (confirm(message)) onConfirm(); return; }
    confirmMessage.textContent = message || 'Are you sure?';
    confirmModal.classList.add('active');
    var clean = function() {
        confirmModal.classList.remove('active');
        confirmYes.onclick = null;
        confirmNo.onclick = null;
    };
    confirmYes.onclick = function() { clean(); onConfirm(); };
    confirmNo.onclick = clean;
    confirmModal.addEventListener('click', function(e) {
        if (e.target === confirmModal || e.target.classList.contains('confirm-modal__backdrop')) clean();
    }, { once: true });
}

// Prevent cached downloads by adding ts param
function downloadResults(format) {
    closeDownloadChooser();
    if (!downloadBtn) return;
    var originalText = downloadBtn.textContent;
    downloadBtn.classList.add('loading');
    downloadBtn.textContent = 'Menyiapkan...';

    var params = new URLSearchParams();
    params.set('format', format === 'csv' ? 'csv' : 'xlsx');
    params.set('ts', Date.now());
    var url = '/download?' + params.toString();

    fetch(url, { cache: 'no-store' })
      .then(function(r){ if (!r.ok) throw new Error(); return r.blob(); })
      .then(function(blob){
          var dlUrl = window.URL.createObjectURL(blob);
          var a = document.createElement('a');
          a.href = dlUrl;
          a.download = ''; // server sets name; fallback below
          document.body.appendChild(a);
          a.click();
          window.URL.revokeObjectURL(dlUrl);
          document.body.removeChild(a);
      })
      .catch(function(){})
      .finally(function(){
          downloadBtn.classList.remove('loading');
          downloadBtn.textContent = originalText;
      });
}

function downloadTemplate(format) {
    window.location.href = '/download-template?format=' + (format || 'xlsx');
}

function useDummy() {
    // Just download the dummy CSV; user can upload it manually afterward.
    window.location.href = '/dummy';
}

function clearHistoryAll() {
    showConfirm('Remove all history and related files?', function() {
        fetch('/history/clear', { method: 'DELETE' })
          .then(function(r){ return r.json(); })
          .then(function(){ safe(loadHistory); })
          .catch(function(){ safe(loadHistory); });
    });
}

function initCookieConsent() {
    var consent = localStorage.getItem('cookie-consent');
    if (!consent && cookieBanner) {
        cookieBanner.classList.add('show');
    }
    if (cookieAccept) {
        cookieAccept.addEventListener('click', function() {
            localStorage.setItem('cookie-consent', 'accepted');
            if (cookieBanner) cookieBanner.classList.remove('show');
        });
    }
    if (cookieDecline) {
        cookieDecline.addEventListener('click', function() {
            localStorage.setItem('cookie-consent', 'declined');
            if (cookieBanner) cookieBanner.classList.remove('show');
        });
    }
}