"""
Backup & Restore Utility for Admin Panel Pulsa
Run this script to backup or restore database

Usage:
    python backup.py backup              # Backup now
    python backup.py restore             # Restore latest backup
    python backup.py restore 20241219    # Restore specific date
    python backup.py list                # List all backups
    python backup.py clean               # Keep only last 7 backups
"""
import os
import sys
import shutil
from datetime import datetime
from pathlib import Path


# Configuration
APP_DIR = Path(__file__).parent
INSTANCE_DIR = APP_DIR / 'instance'
BACKUP_DIR = APP_DIR / 'backups'
DB_FILE = INSTANCE_DIR / 'pulsa_admin.db'
MAX_BACKUPS = 7  # Keep last 7 backups


def ensure_backup_dir():
    """Create backup directory if not exists"""
    BACKUP_DIR.mkdir(exist_ok=True)


def get_backup_filename():
    """Generate backup filename with timestamp"""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    return f'pulsa_admin_{timestamp}.db'


def backup():
    """Create a backup of the database"""
    ensure_backup_dir()
    
    if not DB_FILE.exists():
        print(f"❌ Database not found: {DB_FILE}")
        print("   Run the app first to create the database.")
        return False
    
    backup_file = BACKUP_DIR / get_backup_filename()
    shutil.copy2(DB_FILE, backup_file)
    
    # Get file size
    size_kb = backup_file.stat().st_size / 1024
    
    print(f"✅ Backup created successfully!")
    print(f"   📁 File: {backup_file.name}")
    print(f"   📊 Size: {size_kb:.1f} KB")
    print(f"   📍 Path: {backup_file}")
    
    return True


def auto_backup():
    """
    Auto backup on app startup (called from app.py)
    Only creates backup if last backup is older than 1 hour
    Returns True if backup was created
    """
    ensure_backup_dir()
    
    if not DB_FILE.exists():
        return False
    
    # Check if backup already exists today
    today = datetime.now().strftime('%Y%m%d')
    existing_backups = list(BACKUP_DIR.glob(f'pulsa_admin_{today}*.db'))
    
    if existing_backups:
        # Already backed up today
        return False
    
    # Create backup
    backup_file = BACKUP_DIR / get_backup_filename()
    shutil.copy2(DB_FILE, backup_file)
    
    print(f"[{datetime.now()}] Auto backup created: {backup_file.name}")
    
    # Clean old backups
    clean_old_backups(silent=True)
    
    return True


def list_backups():
    """List all available backups"""
    ensure_backup_dir()
    
    backups = sorted(BACKUP_DIR.glob('pulsa_admin_*.db'), reverse=True)
    
    if not backups:
        print("📭 No backups found.")
        return []
    
    print(f"\n📦 Available Backups ({len(backups)} files):\n")
    print(f"{'No.':<5} {'Filename':<35} {'Size':<12} {'Date'}")
    print("-" * 70)
    
    for i, backup in enumerate(backups, 1):
        size_kb = backup.stat().st_size / 1024
        # Parse date from filename
        parts = backup.stem.replace('pulsa_admin_', '').split('_')
        if len(parts) >= 2:
            date_str = parts[0]
            time_str = parts[1] if len(parts) > 1 else ''
            try:
                dt = datetime.strptime(f'{date_str}_{time_str}', '%Y%m%d_%H%M%S')
                formatted_date = dt.strftime('%Y-%m-%d %H:%M:%S')
            except:
                formatted_date = 'Unknown'
        else:
            formatted_date = 'Unknown'
        
        print(f"{i:<5} {backup.name:<35} {size_kb:>8.1f} KB   {formatted_date}")
    
    print()
    return backups


def restore(backup_identifier=None):
    """
    Restore database from backup
    
    Args:
        backup_identifier: Date (YYYYMMDD) or full filename or None for latest
    """
    ensure_backup_dir()
    
    backups = sorted(BACKUP_DIR.glob('pulsa_admin_*.db'), reverse=True)
    
    if not backups:
        print("❌ No backups found to restore.")
        return False
    
    backup_file = None
    
    if backup_identifier is None:
        # Restore latest
        backup_file = backups[0]
        print(f"📄 Restoring latest backup: {backup_file.name}")
    else:
        # Find matching backup
        for b in backups:
            if backup_identifier in b.name:
                backup_file = b
                break
        
        if backup_file is None:
            print(f"❌ Backup not found matching: {backup_identifier}")
            print("\nAvailable backups:")
            list_backups()
            return False
    
    # Confirm
    print(f"\n⚠️  WARNING: This will REPLACE the current database!")
    print(f"   Current DB: {DB_FILE}")
    print(f"   Backup:     {backup_file}")
    
    confirm = input("\n   Continue? (yes/no): ").strip().lower()
    
    if confirm != 'yes':
        print("❌ Restore cancelled.")
        return False
    
    # Create backup of current db before restore
    if DB_FILE.exists():
        pre_restore_backup = BACKUP_DIR / f'pre_restore_{datetime.now().strftime("%Y%m%d_%H%M%S")}.db'
        shutil.copy2(DB_FILE, pre_restore_backup)
        print(f"   💾 Pre-restore backup: {pre_restore_backup.name}")
    
    # Restore
    shutil.copy2(backup_file, DB_FILE)
    
    print(f"\n✅ Database restored successfully!")
    print(f"   📍 Restart the app to use restored database.")
    
    return True


def clean_old_backups(silent=False):
    """Remove old backups, keep only MAX_BACKUPS most recent"""
    ensure_backup_dir()
    
    backups = sorted(BACKUP_DIR.glob('pulsa_admin_*.db'), reverse=True)
    
    if len(backups) <= MAX_BACKUPS:
        if not silent:
            print(f"✅ No cleanup needed. {len(backups)} backups (max: {MAX_BACKUPS})")
        return
    
    to_delete = backups[MAX_BACKUPS:]
    
    if not silent:
        print(f"\n🗑️  Removing {len(to_delete)} old backups...")
    
    for backup in to_delete:
        backup.unlink()
        if not silent:
            print(f"   Deleted: {backup.name}")
    
    if not silent:
        print(f"\n✅ Cleanup complete. Kept {MAX_BACKUPS} most recent backups.")


def main():
    """Main CLI handler"""
    if len(sys.argv) < 2:
        print(__doc__)
        return
    
    command = sys.argv[1].lower()
    
    if command == 'backup':
        backup()
    elif command == 'restore':
        identifier = sys.argv[2] if len(sys.argv) > 2 else None
        restore(identifier)
    elif command == 'list':
        list_backups()
    elif command == 'clean':
        clean_old_backups()
    else:
        print(f"❌ Unknown command: {command}")
        print(__doc__)


if __name__ == '__main__':
    main()
