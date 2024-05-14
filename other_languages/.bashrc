# Function to set up CAN interface with specified bitrate
can_setup() {
    if [ $# -ne 2 ]; then
        echo "Usage: can_setup <interface> <bitrate>"
        return 1
    fi

    local interface="$1"
    local bitrate="$2"

    sudo ip link set "$interface" type can bitrate "$bitrate"
    sudo ip link set up "$interface"
}
