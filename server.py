import streamlit as st
import random
import numpy as np
from datetime import datetime
import matplotlib.pyplot as plt
from collections import Counter

# Page config
st.set_page_config(
    page_title="QuantumSecure Chat",
    page_icon="⚛",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for modern design
st.markdown("""
<style>
    .status-container {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 10px;
        color: white;
        margin-bottom: 20px;
    }
    .status-item {
        display: inline-block;
        margin-right: 30px;
    }
    .quantum-header {
        color: #667eea;
        font-weight: bold;
        font-size: 1.3em;
        margin-bottom: 10px;
    }
    .chat-bubble-user {
        background: #667eea;
        color: white;
        padding: 10px 15px;
        border-radius: 15px;
        margin: 5px 0;
        width: fit-content;
        margin-left: auto;
    }
    .chat-bubble-system {
        background: #e8eef7;
        color: #333;
        padding: 10px 15px;
        border-radius: 15px;
        margin: 5px 0;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'key' not in st.session_state:
    st.session_state.key = None
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []
if 'mode' not in st.session_state:
    st.session_state.mode = "Encrypt"
if 'qber' not in st.session_state:
    st.session_state.qber = None

# BB84 Simulation Functions
def generate_random_bits(n):
    """Generate n random bits"""
    return [random.randint(0, 1) for _ in range(n)]

def generate_random_bases(n):
    """Generate n random bases (0 = rectilinear +, 1 = diagonal x)"""
    return [random.randint(0, 1) for _ in range(n)]

def encode_bits(bits, bases):
    """Encode bits using bases"""
    return [(bit, base) for bit, base in zip(bits, bases)]

def measure_qubits(encoded_bits, measurement_bases, eve_present=False, eve_bases=None):
    """Measure qubits and return results"""
    results = []
    eve_detected = False
    
    for i, (bit, encoding_base) in enumerate(encoded_bits):
        measure_base = measurement_bases[i]
        
        if eve_present and eve_bases:
            # Eve measures first
            eve_measure_base = eve_bases[i]
            if eve_measure_base == encoding_base:
                eve_result = bit
            else:
                eve_result = random.randint(0, 1)
            
            # Bob measures Eve's result
            if measure_base == encoding_base:
                bob_result = eve_result if eve_measure_base == encoding_base else random.randint(0, 1)
            else:
                bob_result = random.randint(0, 1)
                eve_detected = True
        else:
            # Normal case: Bob measures directly
            if measure_base == encoding_base:
                bob_result = bit
            else:
                bob_result = random.randint(0, 1)
        
        results.append(bob_result)
    
    return results

def sift_keys(bits, alice_bases, bob_bases, bob_results):
    """Keep only bits where bases matched"""
    sifted_key = []
    matching_indices = []
    
    for i, (alice_base, bob_base) in enumerate(zip(alice_bases, bob_bases)):
        if alice_base == bob_base:
            sifted_key.append(bob_results[i])
            matching_indices.append(i)
    
    return sifted_key, matching_indices

def calculate_qber(alice_bits, bob_results, matching_indices, eve_present=False):
    """Calculate Quantum Bit Error Rate"""
    if not matching_indices:
        return 0
    
    errors = 0
    for idx in matching_indices:
        if alice_bits[idx] != bob_results[idx]:
            errors += 1
    
    qber = (errors / len(matching_indices)) * 100 if matching_indices else 0
    return qber

def run_bb84_simulation(n_qubits=100, eve_present=False):
    """Run complete BB84 simulation"""
    # Alice prepares bits and bases
    alice_bits = generate_random_bits(n_qubits)
    alice_bases = generate_random_bases(n_qubits)
    
    # Bob chooses random bases
    bob_bases = generate_random_bases(n_qubits)
    
    # Eve's bases (if eavesdropper present)
    eve_bases = generate_random_bases(n_qubits) if eve_present else None
    
    # Encode and measure
    encoded = encode_bits(alice_bits, alice_bases)
    bob_results = measure_qubits(encoded, bob_bases, eve_present, eve_bases)
    
    # Sift keys
    sifted_key, matching_indices = sift_keys(alice_bits, alice_bases, bob_bases, bob_results)
    
    # Calculate QBER
    qber = calculate_qber(alice_bits, bob_results, matching_indices, eve_present)
    
    # Check for eavesdropping (QBER > 25% indicates Eve)
    eve_detected = qber > 25 if eve_present else False
    
    return {
        'alice_bits': alice_bits,
        'alice_bases': alice_bases,
        'bob_bases': bob_bases,
        'bob_results': bob_results,
        'matching_indices': matching_indices,
        'sifted_key': sifted_key,
        'qber': qber,
        'eve_detected': eve_detected,
        'eve_bases': eve_bases
    }

# OTP Encryption Functions
def otp_encrypt(message, key):
    """Encrypt message using One-Time Pad"""
    if not key:
        return None
    
    # Convert message to binary
    message_binary = ''.join(format(ord(char), '08b') for char in message)
    
    # Ensure key is long enough
    if len(key) < len(message_binary):
        key = (key * ((len(message_binary) // len(key)) + 1))[:len(message_binary)]
    
    # XOR operation
    ciphertext_binary = ''.join(str(int(m) ^ int(k)) for m, k in zip(message_binary, key[:len(message_binary)]))
    
    return ciphertext_binary

def otp_decrypt(ciphertext, key):
    """Decrypt message using One-Time Pad (XOR is symmetric)"""
    if not key:
        return None
    
    # Ensure key is long enough
    if len(key) < len(ciphertext):
        key = (key * ((len(ciphertext) // len(key)) + 1))[:len(ciphertext)]
    
    # XOR operation (same as encryption)
    plaintext_binary = ''.join(str(int(c) ^ int(k)) for c, k in zip(ciphertext, key[:len(ciphertext)]))
    
    # Convert back to characters
    plaintext = ''
    for i in range(0, len(plaintext_binary), 8):
        byte = plaintext_binary[i:i+8]
        if len(byte) == 8:
            plaintext += chr(int(byte, 2))
    
    return plaintext

# Status Bar
st.markdown("""
<div class="status-container">
    <div class="status-item">🔐 Alice & Bob Connected</div>
    <div class="status-item">🔑 Key Length: """ + (str(len(st.session_state.key)) if st.session_state.key else "No key") + """</div>
    <div class="status-item">📊 QBER: """ + (f"{st.session_state.qber:.2f}%" if st.session_state.qber else "N/A") + """</div>
</div>
""", unsafe_allow_html=True)

st.title("⚛ QuantumSecure Chat")

# Main Layout - Two Columns
col1, col2 = st.columns(2, gap="large")

# ==================== LEFT COLUMN: CHAT INTERFACE ====================
with col1:
    st.markdown('<div class="quantum-header">💬 Secure Chat Interface</div>', unsafe_allow_html=True)
    
    # Chat Display
    st.markdown("### Conversation")
    chat_container = st.container(border=True, height=250)
    with chat_container:
        for msg in st.session_state.chat_history:
            if msg['type'] == 'user':
                st.markdown(f'<div class="chat-bubble-user">{msg["content"]}</div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="chat-bubble-system">{msg["content"]}</div>', unsafe_allow_html=True)
    
    # Message Input
    st.markdown("### Send Message")
    message = st.text_input("Type your message:", key="message_input")
    
    col_send, col_clear = st.columns(2)
    with col_send:
        if st.button("✉ Send", use_container_width=True):
            if message and st.session_state.key:
                # Encrypt message
                ciphertext = otp_encrypt(message, ''.join(map(str, st.session_state.key)))
                st.session_state.chat_history.append({'type': 'user', 'content': message})
                st.session_state.chat_history.append({'type': 'system', 'content': f"Encrypted: {ciphertext[:50]}..."})
                st.rerun()
            elif not st.session_state.key:
                st.warning("⚠ No shared key available. Run BB84 simulation first!")
            else:
                st.warning("⚠ Please type a message.")
    
    with col_clear:
        if st.button("🗑 Clear Chat", use_container_width=True):
            st.session_state.chat_history = []
            st.rerun()
    
    # Encryption/Decryption Mode
    st.markdown("### Encrypt/Decrypt")
    mode = st.radio("Mode:", ["Encrypt", "Decrypt"], horizontal=True)
    
    if mode == "Encrypt":
        encrypt_msg = st.text_area("Message to encrypt:", height=80)
        if st.button("🔒 Encrypt Message"):
            if encrypt_msg and st.session_state.key:
                ciphertext = otp_encrypt(encrypt_msg, ''.join(map(str, st.session_state.key)))
                st.code(ciphertext, language="text")
            elif not st.session_state.key:
                st.error("No key available!")
    else:
        decrypt_msg = st.text_area("Ciphertext to decrypt:", height=80)
        if st.button("🔓 Decrypt Message"):
            if decrypt_msg and st.session_state.key:
                plaintext = otp_decrypt(decrypt_msg, ''.join(map(str, st.session_state.key)))
                if plaintext:
                    st.success(f"Decrypted: {plaintext}")
                else:
                    st.error("Decryption failed - invalid ciphertext length")
            elif not st.session_state.key:
                st.error("No key available!")

# ==================== RIGHT COLUMN: BB84 VISUALIZATION ====================
with col2:
    st.markdown('<div class="quantum-header">⚛ BB84 Quantum Key Distribution</div>', unsafe_allow_html=True)
    
    # Simulation Parameters
    st.markdown("### Simulation Settings")
    n_qubits = st.slider("Number of Qubits:", 10, 500, 100, step=10)
    eve_present = st.checkbox("🕵 Include Eavesdropper (Eve)")
    
    if st.button("▶ Run Simulation", use_container_width=True, type="primary"):
        with st.spinner("Running BB84 simulation..."):
            result = run_bb84_simulation(n_qubits, eve_present)
            st.session_state.qber = result['qber']
            st.session_state.key = result['sifted_key']
            
            # Results in Tabs
            tab1, tab2, tab3, tab4, tab5 = st.tabs([
                "📊 Overview",
                "👩 Alice's Data",
                "👨 Bob's Data",
                "✅ Matching Bases",
                "🔑 Final Key"
            ])
            
            with tab1:
                col_a, col_b = st.columns(2)
                with col_a:
                    st.metric("Matching Bases", len(result['matching_indices']), f"{len(result['matching_indices'])/n_qubits*100:.1f}%")
                with col_b:
                    st.metric("QBER", f"{result['qber']:.2f}%", delta="Eve detected!" if result['eve_detected'] else "Secure", delta_color="inverse" if result['eve_detected'] else "off")
                
                st.markdown(f"*Sifted Key Length:* {len(result['sifted_key'])} bits")
                if result['eve_detected']:
                    st.error("🚨 *EAVESDROPPING DETECTED!* QBER exceeds 25% threshold - Abort communication!")
                else:
                    st.success("✅ *Channel Secure* - QBER within acceptable range")
                
                # QBER Bar Chart
                st.markdown("### QBER Analysis")
                fig, ax = plt.subplots(figsize=(8, 3))
                categories = ['Current QBER', 'Threshold (25%)']
                values = [result['qber'], 25]
                colors = ['#e74c3c' if result['eve_detected'] else '#27ae60', '#f39c12']
                bars = ax.bar(categories, values, color=colors, alpha=0.7, edgecolor='black')
                ax.set_ylabel("QBER (%)")
                ax.set_ylim(0, max(50, result['qber'] + 10))
                for bar, val in zip(bars, values):
                    height = bar.get_height()
                    ax.text(bar.get_x() + bar.get_width()/2., height,
                           f'{val:.2f}%', ha='center', va='bottom', fontweight='bold')
                st.pyplot(fig, use_container_width=True)
            
            with tab2:
                st.markdown("### Alice's Qubits")
                alice_display = []
                for i in range(min(50, n_qubits)):
                    bit_emoji = "🔴" if result['alice_bits'][i] == 1 else "🔵"
                    base_emoji = "➕" if result['alice_bases'][i] == 0 else "❌"
                    alice_display.append(f"{bit_emoji} {base_emoji}")
                
                cols = st.columns(10)
                for idx, display in enumerate(alice_display):
                    with cols[idx % 10]:
                        st.write(display)
                
                if n_qubits > 50:
                    st.info(f"Showing first 50 of {n_qubits} qubits")
            
            with tab3:
                st.markdown("### Bob's Measurements")
                bob_display = []
                for i in range(min(50, n_qubits)):
                    result_emoji = "🔴" if result['bob_results'][i] == 1 else "🔵"
                    base_emoji = "➕" if result['bob_bases'][i] == 0 else "❌"
                    bob_display.append(f"{result_emoji} {base_emoji}")
                
                cols = st.columns(10)
                for idx, display in enumerate(bob_display):
                    with cols[idx % 10]:
                        st.write(display)
                
                if n_qubits > 50:
                    st.info(f"Showing first 50 of {n_qubits} measurements")
            
            with tab4:
                st.markdown("### Matching Bases (Sifted Key)")
                if result['matching_indices']:
                    match_display = []
                    for idx in result['matching_indices'][:50]:
                        bit_emoji = "🔴" if result['sifted_key'][len([i for i in result['matching_indices'][:result['matching_indices'].index(idx)]])] == 1 else "🔵"
                        match_display.append("✅")
                    
                    cols = st.columns(10)
                    for idx_display, display in enumerate(match_display):
                        with cols[idx_display % 10]:
                            st.write(display)
                    
                    st.info(f"✅ {len(result['matching_indices'])} bases matched out of {n_qubits}")
            
            with tab5:
                st.markdown("### Shared Secret Key")
                key_string = ''.join(map(str, result['sifted_key']))
                st.code(key_string, language="text")
                
                st.markdown("### Key Statistics")
                col_x, col_y = st.columns(2)
                with col_x:
                    st.metric("Key Length", len(result['sifted_key']), "bits")
                with col_y:
                    zero_count = result['sifted_key'].count(0)
                    one_count = result['sifted_key'].count(1)
                    balance = abs(zero_count - one_count) / len(result['sifted_key']) * 100 if result['sifted_key'] else 0
                    st.metric("Bit Balance", f"{balance:.1f}% skew", "0s vs 1s")
                
                st.success("🔐 Key successfully established! You can now use it for secure communication.")
    
    # Info Section
    st.markdown("### How BB84 Works")
    with st.expander("📚 Protocol Steps"):
        st.markdown("""
        1. *Photon Transmission*: Alice generates random bits and encodes them using random bases (rectilinear or diagonal)
        2. *Measurement*: Bob receives the photons and measures them using random bases
        3. *Basis Reconciliation*: Alice and Bob publicly compare bases (not the bits!)
        4. *Key Sifting*: They keep only measurements where their bases matched
        5. *QBER Check*: They test a subset of the key for eavesdropping
        6. *Secure Key*: The remaining sifted key is used as a one-time pad
        """)
    
    # Footer
    st.markdown("---")
    st.caption("🚀 Built with Streamlit + Python | Quantum Key Distribution Simulator")