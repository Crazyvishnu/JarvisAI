import { useEffect, useState } from "react";
import Navbar from "../components/Navbar";
import API from "../services/api";
import { setVoiceEnabled } from "../utils/speak";

export default function SettingsPage() {
  const [settings, setSettings] = useState({
    provider: "auto",
    nvidia_api_key: "",
    nvidia_model: "",
    voice: true,
  });

  useEffect(() => {
    API.get("/settings").then((res) => {
      setSettings(res.data);
      setVoiceEnabled(Boolean(res.data.voice));
    });
  }, []);

  function save() {
    API.post("/settings", settings);
    setVoiceEnabled(Boolean(settings.voice));

    alert("Settings Saved");
  }

  return (
    <div className="voicePage">

      <Navbar />

      <div className="settingsCard">

        <h1>⚙ Settings</h1>

        <h3>Provider</h3>

        <select
          value={settings.provider}
          onChange={(e) =>
            setSettings({
              ...settings,
              provider: e.target.value,
            })
          }
        >
          <option value="auto">Auto</option>
          <option value="nvidia">NVIDIA</option>
          <option value="ollama">Ollama</option>
        </select>

        <h3>NVIDIA API Key</h3>

        <input
          type="password"
          value={settings.nvidia_api_key}
          onChange={(e) =>
            setSettings({
              ...settings,
              nvidia_api_key: e.target.value,
            })
          }
        />

        <h3>Model</h3>

        <input
          value={settings.nvidia_model}
          onChange={(e) =>
            setSettings({
              ...settings,
              nvidia_model: e.target.value,
            })
          }
        />

        <h3>Voice Output</h3>

        <label className="toggleRow">
          <input
            type="checkbox"
            checked={settings.voice}
            onChange={(e) =>
              setSettings({
                ...settings,
                voice: e.target.checked,
              })
            }
          />
          <span>{settings.voice ? "Enabled" : "Disabled"}</span>
        </label>

        <button onClick={save}>
          Save Settings
        </button>

      </div>
    </div>
  );
}