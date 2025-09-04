import streamlit as st
import json
import configparser
import yaml  
import xml.etree.ElementTree as ET
from io import StringIO

# ---------------- Base Parser ----------------
class ConfigParserBase:
    def parse(self, content):
        raise NotImplementedError

    def convert(self, data):
        raise NotImplementedError

# ---------------- INI Parser ----------------
class INIParser(ConfigParserBase):
    def parse(self, content):
        parser = configparser.ConfigParser()
        parser.read_string(content)
        return {s: dict(parser.items(s)) for s in parser.sections()}

    def convert(self, data):
        config = configparser.ConfigParser()
        for section, params in data.items():
            config[section] = params
        output = StringIO()
        config.write(output)
        return output.getvalue()

# ---------------- JSON Parser ----------------
class JSONParser(ConfigParserBase):
    def parse(self, content):
        return json.loads(content)

    def convert(self, data):
        return json.dumps(data, indent=2)

# ---------------- YAML Parser ----------------
class YAMLParser(ConfigParserBase):
    def parse(self, content):
        return yaml.safe_load(content)

    def convert(self, data):
        return yaml.dump(data)

# ---------------- XML Parser ----------------
class XMLParser(ConfigParserBase):
    def parse(self, content):
        tree = ET.ElementTree(ET.fromstring(content))
        root = tree.getroot()
        return self.xml_to_dict(root)

    def xml_to_dict(self, element):
        return {
            element.tag: {
                child.tag: child.text for child in element
            }
        }

    def dict_to_xml(self, tag, d):
        elem = ET.Element(tag)
        for key, val in d.items():
            child = ET.SubElement(elem, key)
            child.text = str(val)
        return elem

    def convert(self, data):
        root_key = list(data.keys())[0]
        root_elem = self.dict_to_xml(root_key, data[root_key])
        return ET.tostring(root_elem, encoding='unicode')

# ---------------- ConfigMate Wrapper ----------------
class ConfigMate:
    def __init__(self, file_type):
        self.parser = self.get_parser(file_type)

    def get_parser(self, file_type):
        if file_type == 'ini':
            return INIParser()
        elif file_type == 'json':
            return JSONParser()
        elif file_type in ['yaml', 'yml']:
            return YAMLParser()
        elif file_type == 'xml':
            return XMLParser()
        else:
            raise ValueError("Unsupported file format")

    def parse(self, content):
        return self.parser.parse(content)

    def convert(self, data):
        return self.parser.convert(data)

# ---------------- Streamlit App ----------------
st.title("🛠️ ConfigMate – Universal Configuration File Parser")

uploaded_file = st.file_uploader("Upload a configuration file", type=['ini', 'json', 'yaml', 'yml', 'xml'])

if uploaded_file:
    content = uploaded_file.read().decode('utf-8')
    file_type = uploaded_file.name.split('.')[-1]

    st.subheader("📄 Original File Content")
    st.code(content, language='text')

    st.subheader("🔍 Parsed Configuration")
    try:
        configmate = ConfigMate(file_type)
        parsed_data = configmate.parse(content)
        st.json(parsed_data)

        st.subheader("🔄 Convert To:")
        convert_format = st.selectbox("Select format", ['json', 'yaml', 'ini', 'xml'])

        converter = ConfigMate(convert_format)
        converted_data = converter.convert(parsed_data)

        lang_map = {'json': 'json', 'yaml': 'yaml', 'ini': 'ini', 'xml': 'xml'}
        st.code(converted_data, language=lang_map[convert_format])

        # Smart filename handling
        original_name = uploaded_file.name.rsplit('.', 1)[0]  # strip extension
        download_filename = f"{original_name}.{convert_format}"

        # Correct MIME types
        mime_map = {
            'json': 'application/json',
            'yaml': 'application/x-yaml',
            'ini': 'text/plain',
            'xml': 'application/xml'
        }

        st.download_button(
            label="📥 Download Converted File",
            data=converted_data,
            file_name=download_filename,
            mime=mime_map.get(convert_format, 'text/plain')
        )

    except Exception as e:
        st.error(f"Error: {e}")
