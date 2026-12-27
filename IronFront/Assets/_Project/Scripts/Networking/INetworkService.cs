using System;

namespace IronFront.Networking
{
    /// <summary>
    /// Abstraction for future real multiplayer (authoritative server).
    /// Default project runs local/bot simulation. Do not claim online mode is live until implemented.
    /// </summary>
    public interface INetworkService
    {
        bool IsConnected { get; }
        bool IsServer { get; }
        bool IsClient { get; }
        void Connect(string endpoint);
        void Disconnect();
        void CreateRoom(string mapId, string modeId);
        void JoinRoom(string roomCode);
        void SendPlayerInput(object inputPayload);
        event Action<string> OnStatus;
    }

    public class LocalNetworkStub : INetworkService
    {
        public bool IsConnected => false;
        public bool IsServer => true;
        public bool IsClient => true;
        public event Action<string> OnStatus;
        public void Connect(string endpoint) => OnStatus?.Invoke("Online multiplayer not implemented. Local mode only.");
        public void Disconnect() { }
        public void CreateRoom(string mapId, string modeId) => OnStatus?.Invoke("Room creation requires a real networking backend.");
        public void JoinRoom(string roomCode) => OnStatus?.Invoke("Join requires a real networking backend.");
        public void SendPlayerInput(object inputPayload) { }
    }
}
