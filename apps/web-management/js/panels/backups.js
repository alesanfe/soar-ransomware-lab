// Backup create/list/restore panel.

import {apiFetch, showLoading} from '../util.js';
import {updateServicesStatus} from './metrics.js';

export async function createBackup() {
    showLoading(true);

    try {
        // Empty JSON body — the API auto-generates soar_backup_<ts>.tar.gz
        // (WEB-BACKUP-001: a missing body used to 422 the button forever).
        const response = await apiFetch('/backup/create', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: '{}'
        });

        if (response.ok) {
            const data = await response.json();
            showBackupStatus(`Backup created successfully: ${data.backup_name || data.filename || 'OK'}`, 'success');
            listBackups();
        } else {
            throw new Error(`Failed to create backup (HTTP ${response.status})`);
        }
    } catch (error) {
        showBackupStatus('Failed to create backup: ' + error.message, 'error');
    } finally {
        showLoading(false);
    }
}

export async function listBackups() {
    try {
        const response = await apiFetch('/backup/list');

        if (response.ok) {
            const data = await response.json();
            const backupList = document.getElementById('backupList');

            // Clear existing options
            backupList.innerHTML = '<option value="">Select backup...</option>';

            const backups = Array.isArray(data.backups) ? data.backups : [];
            backups.forEach(backup => {
                const option = document.createElement('option');
                const name = typeof backup === 'object' ? backup.name : backup;
                option.value = name;
                option.textContent = typeof backup === 'object'
                    ? `${backup.name} (${backup.size || ''}, ${backup.date || ''})`
                    : name;
                backupList.appendChild(option);
            });
        }
    } catch (error) {
        showBackupStatus('Failed to list backups: ' + error.message, 'error');
    }
}

export async function restoreBackup() {
    const backupName = document.getElementById('backupList').value;

    if (!backupName) {
        showBackupStatus('Please select a backup to restore', 'error');
        return;
    }

    if (!confirm(`Restore backup "${backupName}"?\n\nThis REPLACES current data and may briefly degrade services.`)) {
        return;
    }

    showLoading(true);

    try {
        const response = await apiFetch('/backup/restore', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({backup_name: backupName})
        });

        if (response.ok) {
            const data = await response.json();
            showBackupStatus(`Backup restored: ${data.message}`, 'success');
            // A restore can flap services — re-check so the status card
            // doesn't keep showing pre-restore health (WEB-BACKUP-002).
            updateServicesStatus();
        } else {
            throw new Error(`Failed to restore backup (HTTP ${response.status})`);
        }
    } catch (error) {
        showBackupStatus('Failed to restore backup: ' + error.message, 'error');
    } finally {
        showLoading(false);
    }
}

function showBackupStatus(message, type) {
    const statusElement = document.getElementById('backupStatus');
    statusElement.textContent = message;
    statusElement.className = `backup-status text-${type}`;

    // Clear status after 5 seconds
    setTimeout(() => {
        statusElement.textContent = '';
        statusElement.className = 'backup-status';
    }, 5000);
}
