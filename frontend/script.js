const API_URL = 'http://localhost:8000';

let allData = [];
let currentPage = 1;
const rowsPerPage = 10;
let searchQuery = '';

document.addEventListener('DOMContentLoaded', () => {
    fetchData();

    // Search listener
    const searchInput = document.getElementById('search-input');
    if (searchInput) {
        searchInput.addEventListener('input', (e) => {
            searchQuery = e.target.value.toLowerCase();
            currentPage = 1; // Reset to the first page on new search
            renderState();
        });
    }
});

async function fetchData() {
    const tableBody = document.getElementById('table-body');
    const loadingState = document.getElementById('loading-state');
    const emptyState = document.getElementById('empty-state');

    // Reset UI
    tableBody.innerHTML = '';
    loadingState.classList.remove('hidden');
    emptyState.classList.add('hidden');

    try {
        const response = await fetch(API_URL);

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const json = await response.json();
        allData = json.data || [];

        loadingState.classList.add('hidden');

        if (allData.length === 0) {
            emptyState.classList.remove('hidden');
            return;
        }

        updateStats(allData);
        renderState();

    } catch (error) {
        console.error("Error fetching data:", error);
        loadingState.classList.add('hidden');
        emptyState.classList.remove('hidden');
        emptyState.querySelector('h3').textContent = 'Connection Error';
        emptyState.querySelector('p').textContent = `Could not connect to the API Gateway. Ensure it is running on ${API_URL}.`;
        emptyState.querySelector('.empty-icon').textContent = '🔌';
    }
}

function updateStats(data) {
    document.getElementById('total-scanned').textContent = data.length;

    const stats = {
        high: data.filter(item => item.criticality === 3).length,
        med: data.filter(item => item.criticality === 2).length,
        low: data.filter(item => item.criticality === 1).length
    };

    // Animate numbers
    animateValue(document.getElementById('high-criticality'), 0, stats.high, 1000);
    animateValue(document.getElementById('med-criticality'), 0, stats.med, 1000);
    animateValue(document.getElementById('low-criticality'), 0, stats.low, 1000);
    animateValue(document.getElementById('total-scanned'), 0, data.length, 1000);
}

function animateValue(obj, start, end, duration) {
    if (start === end) {
        obj.innerHTML = end;
        return;
    }

    let startTimestamp = null;
    const step = (timestamp) => {
        if (!startTimestamp) startTimestamp = timestamp;
        const progress = Math.min((timestamp - startTimestamp) / duration, 1);
        obj.innerHTML = Math.floor(progress * (end - start) + start);
        if (progress < 1) {
            window.requestAnimationFrame(step);
        } else {
            obj.innerHTML = end;
        }
    };
    window.requestAnimationFrame(step);
}

function renderState() {
    const emptyState = document.getElementById('empty-state');

    // Filter data
    const filteredData = allData.filter(item => {
        const urlMatch = (item.url || '').toLowerCase().includes(searchQuery);
        const pathMatch = (item.path || '').toLowerCase().includes(searchQuery);
        return urlMatch || pathMatch;
    });

    if (filteredData.length === 0 && allData.length > 0) {
        document.getElementById('table-body').innerHTML = '<tr><td colspan="3" style="text-align: center; padding: 20px;">No matching results found.</td></tr>';
        renderPagination(0, 0);
        return;
    }

    // Pagination math
    const totalPages = Math.ceil(filteredData.length / rowsPerPage);
    if (currentPage > totalPages && totalPages > 0) currentPage = totalPages;
    if (currentPage < 1) currentPage = 1;

    const startIndex = (currentPage - 1) * rowsPerPage;
    const endIndex = startIndex + rowsPerPage;
    const pagedData = filteredData.slice(startIndex, endIndex);

    renderTable(pagedData);
    renderPagination(filteredData.length, totalPages);
}

function renderPagination(totalItems, totalPages) {
    const container = document.getElementById('pagination-container');
    if (!container) return;

    if (totalItems === 0) {
        container.innerHTML = '';
        return;
    }

    const startRank = (currentPage - 1) * rowsPerPage + 1;
    const endRank = Math.min(currentPage * rowsPerPage, totalItems);

    container.innerHTML = `
        <div class="pagination-info">
            Showing ${startRank} to ${endRank} of ${totalItems} results
        </div>
        <div class="pagination-controls">
            <button class="page-btn" ${currentPage === 1 ? 'disabled' : ''} onclick="changePage(-1)">Previous</button>
            <span class="page-current">Page ${currentPage} of ${totalPages}</span>
            <button class="page-btn" ${currentPage === totalPages ? 'disabled' : ''} onclick="changePage(1)">Next</button>
        </div>
    `;
}

window.changePage = function (delta) {
    currentPage += delta;
    renderState();
};

function renderTable(data) {
    const tbody = document.getElementById('table-body');
    tbody.innerHTML = '';

    // Sort logic: Highest criticality first, then unmapped (-1) at the bottom
    const sortedData = [...data].sort((a, b) => {
        // Treat -1 as lowest possible (or skip logic, -1 means unscanned/unknown)
        return b.criticality - a.criticality;
    });

    sortedData.forEach((item, index) => {
        const tr = document.createElement('tr');
        tr.style.opacity = '0'; // For animation
        tr.classList.add('animate-row');
        tr.style.animationDelay = `${Math.min(index * 0.05, 1)}s`;

        tr.innerHTML = `
            <td>${getBadgeHTML(item.criticality)}</td>
            <td class="url-cell" title="${item.url}">
                ${item.url ? `<a href="${item.url}" target="_blank" rel="noopener noreferrer">${item.url}</a>` : 'N/A'}
            </td>
            <td><span class="path-cell">${item.path}</span></td>
        `;

        tbody.appendChild(tr);
    });
}

function getBadgeHTML(criticality) {
    switch (criticality) {
        case 3:
            return '<span class="badge badge-critical"><span class="badge-dot">●</span> High</span>';
        case 2:
            return '<span class="badge badge-warning"><span class="badge-dot">●</span> Medium</span>';
        case 1:
            return '<span class="badge badge-info"><span class="badge-dot">●</span> Low</span>';
        case 0:
            return '<span class="badge badge-success"><span class="badge-dot">●</span> Clean</span>';
        default:
            return '<span class="badge badge-unknown"><span class="badge-dot">●</span> Unknown</span>';
    }
}
