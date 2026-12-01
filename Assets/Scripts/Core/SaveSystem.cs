using System;
using System.IO;
using Sandbound.Data;
using UnityEngine;

namespace Sandbound.Core
{
    public static class SaveSystem
    {
        private const string DefaultFileName = "sandbound_save.json";

        public static string DefaultSavePath => Path.Combine(Application.persistentDataPath, DefaultFileName);

        public static void Save(SaveData data, string customPath = null)
        {
            if (data == null)
            {
                return;
            }

            string path = string.IsNullOrEmpty(customPath) ? DefaultSavePath : customPath;
            string dir = Path.GetDirectoryName(path);
            if (!string.IsNullOrEmpty(dir) && !Directory.Exists(dir))
            {
                Directory.CreateDirectory(dir);
            }

            string json = JsonUtility.ToJson(data, true);
            File.WriteAllText(path, json);
        }

        public static SaveData Load(string customPath = null)
        {
            string path = string.IsNullOrEmpty(customPath) ? DefaultSavePath : customPath;
            if (!File.Exists(path))
            {
                return new SaveData();
            }

            try
            {
                string json = File.ReadAllText(path);
                SaveData loaded = JsonUtility.FromJson<SaveData>(json);
                return loaded ?? new SaveData();
            }
            catch (Exception ex)
            {
                Debug.LogError($"Failed to load save file at '{path}': {ex.Message}");
                return new SaveData();
            }
        }

        public static void DeleteSave(string customPath = null)
        {
            string path = string.IsNullOrEmpty(customPath) ? DefaultSavePath : customPath;
            if (File.Exists(path))
            {
                File.Delete(path);
            }
        }
    }
}
