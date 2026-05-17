#include "ns3/core-module.h"
#include "ns3/network-module.h"
#include "ns3/wifi-module.h"
#include "ns3/internet-module.h"
#include "ns3/tap-bridge-module.h"
#include "ns3/mobility-module.h"

using namespace ns3;

int main (int argc, char *argv[])
{
  CommandLine cmd;
  cmd.Parse (argc, argv);

  GlobalValue::Bind ("SimulatorImplementationType", StringValue ("ns3::RealtimeSimulatorImpl"));
  GlobalValue::Bind ("ChecksumEnabled", BooleanValue (true));

  // 1. DÜĞÜMLERİ OLUŞTUR (3 Drone + 1 GCS = 4 Düğüm)
  NodeContainer nodes;
  nodes.Create (4); 

  // 2. WIFI KABLOSUZ AĞ AYARLARI
  WifiHelper wifi;
  wifi.SetStandard (WIFI_STANDARD_80211a);
  WifiMacHelper wifiMac;
  wifiMac.SetType ("ns3::AdhocWifiMac");
  YansWifiPhyHelper wifiPhy;
  YansWifiChannelHelper channel = YansWifiChannelHelper::Default ();
  wifiPhy.SetChannel (channel.Create ());
  NetDeviceContainer devices = wifi.Install (wifiPhy, wifiMac, nodes);

  // 3. KONUM (MOBILITY) MODELİ
  MobilityHelper mobility;
  mobility.SetPositionAllocator ("ns3::GridPositionAllocator",
                                 "MinX", DoubleValue (0.0),
                                 "MinY", DoubleValue (0.0),
                                 "DeltaX", DoubleValue (5.0),
                                 "DeltaY", DoubleValue (5.0),
                                 "GridWidth", UintegerValue (2),
                                 "LayoutType", StringValue ("RowFirst"));
  mobility.SetMobilityModel ("ns3::ConstantPositionMobilityModel");
  mobility.Install (nodes);

  // 4. IP PROTOKOLÜ
  InternetStackHelper stack;
  stack.Install (nodes);
  Ipv4AddressHelper address;
  address.SetBase ("10.1.1.0", "255.255.255.0");
  Ipv4InterfaceContainer interfaces = address.Assign (devices);

  // 5. TAP KÖPRÜLERİ (3 Drone + 1 GCS)
  TapBridgeHelper tapBridge;
  tapBridge.SetAttribute ("Mode", StringValue ("UseLocal"));

  tapBridge.SetAttribute ("DeviceName", StringValue ("tap-d1"));
  tapBridge.Install (nodes.Get (0), devices.Get (0));
  tapBridge.SetAttribute ("DeviceName", StringValue ("tap-d2"));
  tapBridge.Install (nodes.Get (1), devices.Get (1));
  tapBridge.SetAttribute ("DeviceName", StringValue ("tap-d3"));
  tapBridge.Install (nodes.Get (2), devices.Get (2));
  
  tapBridge.SetAttribute ("DeviceName", StringValue ("tap-gcs"));
  tapBridge.Install (nodes.Get (3), devices.Get (3));

  std::cout << "--------------------------------------------------" << std::endl;
  std::cout << "[TEZ] 3 DRONLU SIBER AG BASLATILDI (NS-3)" << std::endl;
  std::cout << "Aktif: tap-d1 (UAV0), tap-d2 (UAV1), tap-d3 (UAV2), tap-gcs" << std::endl;
  std::cout << "--------------------------------------------------" << std::endl;

  Simulator::Stop (Seconds (36000.0));
  Simulator::Run ();
  Simulator::Destroy ();
  return 0;
}
