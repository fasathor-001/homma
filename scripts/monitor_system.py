import psutil
import logging
import time
import threading
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List

class SystemMonitor:
    """
    Production system monitoring for trading bot
    """
    
    def __init__(self):
        self.setup_logging()
        self.is_monitoring = False
        self.metrics_history = []
        self.alerts = []
        
        # Monitoring thresholds
        self.thresholds = {
            'cpu_warning': 80,
            'cpu_critical': 90,
            'memory_warning': 85,
            'memory_critical': 95,
            'disk_warning': 90,
            'disk_critical': 95,
            'network_timeout': 5  # seconds
        }
        
        logging.info("🚀 System Monitor initialized")
    
    def setup_logging(self):
        """Setup production logging"""
        log_dir = "data/logs"
        os.makedirs(log_dir, exist_ok=True)
        
        self.logger = logging.getLogger("SystemMonitor")
    
    def start(self):
        """Start system monitoring"""
        self.is_monitoring = True
        self.logger.info("Starting system monitoring...")
        
        check_count = 0
        
        while self.is_monitoring:
            try:
                check_count += 1
                
                # Perform system checks
                self.check_system_health()
                self.check_disk_space()
                self.check_memory_usage()
                self.check_cpu_usage()
                self.check_network_connectivity()
                self.check_process_health()
                
                # Log status every 10 checks (5 minutes)
                if check_count % 10 == 0:
                    self.log_status_report()
                
                # Save metrics every hour
                if check_count % 120 == 0:
                    self.save_metrics()
                
                time.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                self.logger.error(f"System monitor error: {e}")
                time.sleep(60)  # Wait longer on error
    
    def stop(self):
        """Stop system monitoring"""
        self.is_monitoring = False
        self.logger.info("System monitoring stopped")
    
    def check_system_health(self):
        """Check overall system health"""
        metrics = self.get_system_metrics()
        
        # Check critical thresholds
        critical_issues = []
        warning_issues = []
        
        if metrics['cpu_percent'] > self.thresholds['cpu_critical']:
            critical_issues.append(f"CPU: {metrics['cpu_percent']}%")
        elif metrics['cpu_percent'] > self.thresholds['cpu_warning']:
            warning_issues.append(f"CPU: {metrics['cpu_percent']}%")
        
        if metrics['memory_percent'] > self.thresholds['memory_critical']:
            critical_issues.append(f"Memory: {metrics['memory_percent']}%")
        elif metrics['memory_percent'] > self.thresholds['memory_warning']:
            warning_issues.append(f"Memory: {metrics['memory_percent']}%")
        
        if metrics['disk_usage'] > self.thresholds['disk_critical']:
            critical_issues.append(f"Disk: {metrics['disk_usage']}%")
        elif metrics['disk_usage'] > self.thresholds['disk_warning']:
            warning_issues.append(f"Disk: {metrics['disk_usage']}%")
        
        # Create alerts
        if critical_issues:
            self.create_alert(
                f"CRITICAL: System resources exceeded - {', '.join(critical_issues)}",
                'critical'
            )
        elif warning_issues:
            self.create_alert(
                f"WARNING: High system usage - {', '.join(warning_issues)}",
                'warning'
            )
    
    def check_disk_space(self):
        """Check disk space usage"""
        try:
            disk_usage = psutil.disk_usage('/')
            usage_percent = disk_usage.percent
            
            if usage_percent > self.thresholds['disk_critical']:
                self.create_alert(
                    f"CRITICAL: Disk space critically low - {usage_percent:.1f}% used",
                    'critical'
                )
            elif usage_percent > self.thresholds['disk_warning']:
                self.create_alert(
                    f"WARNING: Disk space low - {usage_percent:.1f}% used",
                    'warning'
                )
                
        except Exception as e:
            self.logger.error(f"Disk space check error: {e}")
    
    def check_memory_usage(self):
        """Check memory usage"""
        try:
            memory = psutil.virtual_memory()
            usage_percent = memory.percent
            
            if usage_percent > self.thresholds['memory_critical']:
                self.create_alert(
                    f"CRITICAL: Memory usage critical - {usage_percent:.1f}%",
                    'critical'
                )
            elif usage_percent > self.thresholds['memory_warning']:
                self.create_alert(
                    f"WARNING: High memory usage - {usage_percent:.1f}%",
                    'warning'
                )
                
        except Exception as e:
            self.logger.error(f"Memory check error: {e}")
    
    def check_cpu_usage(self):
        """Check CPU usage"""
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            
            if cpu_percent > self.thresholds['cpu_critical']:
                self.create_alert(
                    f"CRITICAL: CPU usage critical - {cpu_percent:.1f}%",
                    'critical'
                )
            elif cpu_percent > self.thresholds['cpu_warning']:
                self.create_alert(
                    f"WARNING: High CPU usage - {cpu_percent:.1f}%",
                    'warning'
                )
                
        except Exception as e:
            self.logger.error(f"CPU check error: {e}")
    
    def check_network_connectivity(self):
        """Check network connectivity"""
        try:
            import socket
            
            # Test connection to Google DNS
            socket.create_connection(("8.8.8.8", 53), timeout=self.thresholds['network_timeout'])
            
        except OSError:
            self.create_alert(
                "WARNING: Network connectivity issues detected",
                'warning'
            )
        except Exception as e:
            self.logger.error(f"Network check error: {e}")
    
    def check_process_health(self):
        """Check if key processes are running"""
        try:
            # Check if Python processes are running
            python_processes = []
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    if proc.info['cmdline'] and 'python' in proc.info['cmdline'][0].lower():
                        python_processes.append(proc.info)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            
            if len(python_processes) == 0:
                self.create_alert(
                    "CRITICAL: No Python processes found - trading may be stopped",
                    'critical'
                )
                
        except Exception as e:
            self.logger.error(f"Process health check error: {e}")
    
    def get_system_metrics(self) -> Dict:
        """Get current system metrics"""
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            boot_time = psutil.boot_time()
            
            metrics = {
                'timestamp': datetime.now().isoformat(),
                'cpu_percent': cpu_percent,
                'memory_percent': memory.percent,
                'memory_used_gb': memory.used / (1024**3),
                'memory_total_gb': memory.total / (1024**3),
                'disk_usage': disk.percent,
                'disk_used_gb': disk.used / (1024**3),
                'disk_total_gb': disk.total / (1024**3),
                'boot_time': boot_time,
                'uptime_seconds': time.time() - boot_time,
                'active_processes': len(psutil.pids())
            }
            
            # Add to history
            self.metrics_history.append(metrics)
            
            # Keep only last 1000 metrics
            if len(self.metrics_history) > 1000:
                self.metrics_history = self.metrics_history[-1000:]
            
            return metrics
            
        except Exception as e:
            self.logger.error(f"Error getting system metrics: {e}")
            return {}
    
    def create_alert(self, message: str, level: str = 'info'):
        """Create system alert"""
        alert = {
            'id': len(self.alerts) + 1,
            'timestamp': datetime.now().isoformat(),
            'message': message,
            'level': level,
            'acknowledged': False
        }
        
        self.alerts.append(alert)
        
        # Keep only last 100 alerts
        if len(self.alerts) > 100:
            self.alerts = self.alerts[-100:]
        
        # Log alert
        if level == 'critical':
            self.logger.critical(f"ALERT: {message}")
        elif level == 'warning':
            self.logger.warning(f"ALERT: {message}")
        else:
            self.logger.info(f"ALERT: {message}")
    
    def log_status_report(self):
        """Log system status report"""
        metrics = self.get_system_metrics()
        
        self.logger.info("📊 System Status Report:")
        self.logger.info(f"   CPU: {metrics.get('cpu_percent', 0):.1f}%")
        self.logger.info(f"   Memory: {metrics.get('memory_percent', 0):.1f}%")
        self.logger.info(f"   Disk: {metrics.get('disk_usage', 0):.1f}%")
        self.logger.info(f"   Uptime: {self.format_uptime(metrics.get('uptime_seconds', 0))}")
        self.logger.info(f"   Active Alerts: {len([a for a in self.alerts if not a['acknowledged']])}")
    
    def save_metrics(self):
        """Save metrics to file"""
        try:
            metrics_file = "data/system_metrics.json"
            os.makedirs(os.path.dirname(metrics_file), exist_ok=True)
            
            with open(metrics_file, 'w') as f:
                json.dump({
                    'metrics_history': self.metrics_history[-500:],  # Last 500 points
                    'alerts': self.alerts,
                    'last_updated': datetime.now().isoformat()
                }, f, indent=2)
                
        except Exception as e:
            self.logger.error(f"Error saving metrics: {e}")
    
    def format_uptime(self, seconds: float) -> str:
        """Format uptime as human readable string"""
        days = seconds // (24 * 3600)
        seconds = seconds % (24 * 3600)
        hours = seconds // 3600
        seconds %= 3600
        minutes = seconds // 60
        seconds %= 60
        
        if days > 0:
            return f"{int(days)}d {int(hours)}h {int(minutes)}m"
        elif hours > 0:
            return f"{int(hours)}h {int(minutes)}m"
        else:
            return f"{int(minutes)}m {int(seconds)}s"
    
    def get_monitoring_report(self) -> Dict:
        """Get comprehensive monitoring report"""
        current_metrics = self.get_system_metrics()
        
        return {
            'current_metrics': current_metrics,
            'recent_alerts': [a for a in self.alerts[-20:] if not a['acknowledged']],
            'system_health': self.assess_system_health(),
            'thresholds': self.thresholds,
            'monitoring_active': self.is_monitoring
        }
    
    def assess_system_health(self) -> str:
        """Assess overall system health"""
        metrics = self.get_system_metrics()
        
        critical_count = len([a for a in self.alerts if a['level'] == 'critical' and not a['acknowledged']])
        warning_count = len([a for a in self.alerts if a['level'] == 'warning' and not a['acknowledged']])
        
        if critical_count > 0:
            return 'critical'
        elif warning_count > 0:
            return 'warning'
        elif (metrics.get('cpu_percent', 0) > 70 or 
              metrics.get('memory_percent', 0) > 70 or
              metrics.get('disk_usage', 0) > 80):
            return 'degraded'
        else:
            return 'healthy'

# Global monitor instance
system_monitor = SystemMonitor()

if __name__ == "__main__":
    # Test the system monitor
    monitor = SystemMonitor()
    
    try:
        monitor.start()
    except KeyboardInterrupt:
        monitor.stop()