#! /system/bin/python
import re
import subprocess
import time
import struct
import os
import datetime
import thread

uint32_max_prime = 4294967291

pm_test_output = subprocess.Popen(["/system/bin/test_rtos_raw"], stdout=subprocess.PIPE)

def check_param_output():
    while True:
        line = pm_test_output.stdout.readline()
        try:
            ret = re.match(r"^Test Finish!", line)
            if ret:
                break
            ret = re.match(r'^test: ', line)
            if ret:
                if re.search(r'success', line):
                    print "[success]" + line,
                else:
                    print "[failed]" + line,
        except IOError:
            break

time.sleep(5)
check_param_output()

def compute_hash_by_name(name):
    name += "_0"
    hash = 0
    for ch in iter(name):
        hash = ((hash * 256) + ord(ch)) % uint32_max_prime

    hex_str = hex(hash & 0xffffffff).strip('0x')
    hexs = re.findall('[a-fA-F0-9]{2}', hex_str)
    hexs.reverse()
    return "".join(hexs)

def int_value_to_hex(value, length):
    hex_str = hex(value).strip('0x')
    if (len(hex_str) % 2 == 1):
        hex_str = '0' + hex_str
    hexs = re.findall('[a-fA-F0-9]{2}', hex_str)
    hexs.reverse()
    result = "".join(hexs)
    if len(result) / 2 < length:
        result += '00' * (length - (len(result) / 2))

    return result

def float_to_int(f):
    return struct.unpack('<I', struct.pack('<f', f))[0]

def float_value_to_hex(value):
    return int_value_to_hex(float_to_int(value), 4)

def dji_mb_ctrl_send(read, send_data, expected):
    expected = expected.rstrip('0')
    cmd_array = ["dji_mb_ctrl", "-S", "test", "-R", "diag", "-g" "23", "-t", "4", "-s", "03", "-c", "F8", send_data]
    if not read:
        cmd_array = ["dji_mb_ctrl", "-S", "test", "-R", "diag", "-g" "23", "-t", "4", "-s", "03", "-c", "F9", send_data]

    output = subprocess.Popen(cmd_array, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    stdout, stderr = output.communicate()
    lines = stdout.split("\n")
    resp_len = 0
    resp_index = 0
    for index in range(len(lines)):
        line = lines[index]
        if re.match("^Resp message", line):
            resp_len = re.findall(r'len = [0-9]+,', line)
            if not resp_len:
                break
            else:
                resp_index = index
                break

    hex_content = ""
    if resp_index != 0 and resp_index < len(lines):
        hex_content = "".join(lines[resp_index+1:])
        hex_content = re.sub(r'[\r\n\t ]', "", hex_content).rstrip('0')
        if hex_content.lower() == expected.lower():
            return True

    return False


def read_param_test(name, expected_value):
    hash_str = compute_hash_by_name(name)
    ret_str = ""
    if (type(expected_value) is int):
        ret_str = "00" + hash_str + int_value_to_hex(expected_value, 4)
    elif type(expected_value) is float:
        ret_str = "00" + hash_str + float_value_to_hex(expected_value)
    else:
        print "expected_value type error, need number"
        return False

    return dji_mb_ctrl_send(read=True, send_data=hash_str, expected=ret_str)

def write_param_test(name, expected_value, length):
    hash_str = ""
    ret_str = ""
    if type(expected_value) is int:
        hash_str = compute_hash_by_name(name) + int_value_to_hex(expected_value, length)
        ret_str = "00" + compute_hash_by_name(name) + int_value_to_hex(expected_value, length)
    elif type(expected_value) is float:
        hash_str = compute_hash_by_name(name) + float_value_to_hex(expected_value)
        ret_str = "00" + compute_hash_by_name(name) + float_value_to_hex(expected_value)
    else:
        print "expected_value type error, need number"
        return False

    return dji_mb_ctrl_send(read=False, send_data=hash_str, expected=ret_str)


def do_test(name, ret_var, need_var):
    if ret_var == need_var:
        print "[success] do {} success".format(name)
    else:
        print "[failed] do {} failed, ret: {}, need: {}".format(name, ret_var, need_var)


do_test("read_int_var", read_param_test("var0_1", 1), True)
do_test("read_float_var", read_param_test("var0_3", 2.33), True)
do_test("write_int_var", write_param_test("var0_1", 10, 4), True)
do_test("read_int_var_wrote", read_param_test("var0_1", 10), True)
do_test("write_int_var_back", write_param_test("var0_1", 1, 4), True)
do_test("write_float_var", write_param_test("var0_3", 4.0, 4), False)
do_test("read_float_var_wrote", read_param_test("var0_3", 2.33), True)
do_test("read_normal_param", read_param_test("var1_1", 1), True)
do_test("read_param_with_S", read_param_test('var1_2', 2), True)
do_test("write_param_with_S", write_param_test('var1_2', 3, 4), True)
do_test("write_param_no_priv", write_param_test('var1_3', 4, 4), False)
do_test("read_repeat_block_0", read_param_test('repeat_var_0', 1), True)
do_test("read_repeat_block_1", read_param_test('repeat_var_1', 2), True)
do_test("read_repeat_block_2", read_param_test("repeat_var_3", 1), False)
do_test("read_repeat_block_3", read_param_test("repeat_var_4", 2), False)
do_test("read_repeat_block_4", read_param_test("repeat_var_5", 2), False)
do_test("read_repeat_block_5", read_param_test("var6_0", 1), False)
do_test("read_repeat_block_6", read_param_test("var7_0", 1), False)
do_test("read_repeat_block_7", read_param_test("var8_0", 1), False)
do_test("read_repeat_block_8", read_param_test("var9_0", 1), False)
do_test("read_repeat_block_8", read_param_test("var10_0", 2), False)

time.sleep(2)
pm_test_output.kill()
pm_test_output.terminate()
time.sleep(2)

pm_test_output = subprocess.Popen(["/system/bin/test_rtos_raw"], stdout=subprocess.PIPE)
time.sleep(2)
do_test("read_param_with_S_after_reboot", read_param_test('var1_2', 3), True)

pm_test_output.terminate()