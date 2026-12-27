using System;
using System.Collections.Generic;
using UnityEngine;

namespace IronFront.Core
{
    /// <summary>
    /// Minimal service locator for project services. Registered by Bootstrapper.
    /// </summary>
    public static class ServiceLocator
    {
        private static readonly Dictionary<Type, object> Services = new();

        public static void Register<T>(T service) where T : class
        {
            var type = typeof(T);
            if (Services.ContainsKey(type))
            {
                Debug.LogWarning($"[ServiceLocator] Replacing service {type.Name}");
                Services[type] = service;
                return;
            }
            Services.Add(type, service);
        }

        public static T Get<T>() where T : class
        {
            var type = typeof(T);
            if (Services.TryGetValue(type, out var service)) return (T)service;
            Debug.LogError($"[ServiceLocator] Missing service {type.Name}");
            return null;
        }

        public static bool TryGet<T>(out T service) where T : class
        {
            if (Services.TryGetValue(typeof(T), out var obj))
            {
                service = (T)obj;
                return true;
            }
            service = null;
            return false;
        }

        public static void Unregister<T>() where T : class => Services.Remove(typeof(T));

        public static void Clear() => Services.Clear();
    }
}
