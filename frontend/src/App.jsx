import './App.css'

function App() {
  // Mock data for frontend testing
 
  const securityAlerts = 3
  const systemStatus = 'Demo Mode'
  const devices = [
  {
    id: 1,
    name: 'Sensor-01',
    type: 'Temperature',
    status: 'Online'
  },
  {
    id: 2,
    name: 'Sensor-02',
    type: 'Pressure',
    status: 'Online'
  },
  {
    id: 3,
    name: 'Sensor-03',
    type: 'Humidity',
    status: 'Offline'
  }
]
const totalDevices = devices.length

const activeDevices = devices.filter(
  (device) => device.status === 'Online'
).length
  return (
    <main className="dashboard">

      <header className="dashboard-header">
        <h1>Q-IoT Sentinel</h1>
        <p>Industrial IoT Security Dashboard</p>
      </header>

      <section className="overview">
        <h2>System Overview</h2>

        <p className="demo-note">
          Demo data only — not connected to real devices.
        </p>

        <div className="cards">

          <div className="card">
            <h3>Total Devices</h3>
            <p>{totalDevices}</p>
          </div>

          <div className="card">
            <h3>Active Devices</h3>
            <p>{activeDevices}</p>
          </div>

          <div className="card">
            <h3>Security Alerts</h3>
            <p>{securityAlerts}</p>
          </div>

          <div className="card">
            <h3>System Status</h3>
            <p>{systemStatus}</p>
          </div>

        </div>
      </section>
<section className="devices-section">
  <h2>IoT Devices</h2>

  <p className="demo-note">
    Simulated device data for frontend testing.
  </p>

  <div className="table-container">
    <table className="devices-table">
      <thead>
        <tr>
          <th>Device Name</th>
          <th>Type</th>
          <th>Status</th>
        </tr>
      </thead>

      <tbody>
        {devices.map((device) => (
          <tr key={device.id}>
            <td>{device.name}</td>
            <td>{device.type}</td>
            <td>
              <span
                className={
                  device.status === 'Online'
                    ? 'status-online'
                    : 'status-offline'
                }
              >
                {device.status}
              </span>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  </div>
</section>
    </main>
  )
}

export default App