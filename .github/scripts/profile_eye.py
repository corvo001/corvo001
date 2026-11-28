"""The original CORVO eye geometry from the profile banner."""


def render_eye(x, y, width, height):
    return f'''<svg x="{x}" y="{y}" width="{width}" height="{height}" viewBox="101 17 98 190" aria-hidden="true">
  <g class="eye-line" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">
    <path pathLength="100" d="M104 94.7 C115 79.5 132 69.5 150 69.5 C168 69.5 185 79.5 196 94.7 C185 109.2 169 119.5 150 119.5 C131 119.5 115 109.2 104 94.7 Z"/>
    <circle pathLength="100" cx="150" cy="94.7" r="13.1"/>
    <path pathLength="100" d="M150 20 L150 57.7"/>
    <path pathLength="100" d="M127.7 34.7 L135.7 58.3"/>
    <path pathLength="100" d="M172.3 34.7 L164.3 58.5"/>
    <path pathLength="100" d="M111.9 49.3 L121.1 64.4"/>
    <path pathLength="100" d="M188.9 48.9 L179.1 64.4"/>
    <path pathLength="100" d="M123.8 112.3 L123.4 132.8"/>
    <path pathLength="100" d="M150 119.5 L150 145.9"/>
    <path pathLength="100" d="M175.8 112.7 L176.2 132.8"/>
    <path pathLength="100" d="M123.4 132.8 C112 141 112 157 123.4 171.3 C134.8 157 134.8 141 123.4 132.8 Z"/>
    <path pathLength="100" d="M123.4 132.8 L123.4 171.3 M123.4 140 L115 147.7 M123.4 140 L131.4 147.1 M123.4 147.5 L116 156.7 M123.4 147.5 L130.8 157.1"/>
    <path pathLength="100" d="M150 145.9 C136.5 160 137 181 150 204 C163 181 163.5 160 150 145.9 Z"/>
    <path pathLength="100" d="M150 145.9 L150 204 M150 158.6 L140.8 173.9 M150 158.6 L159 174.1 M150 172.9 L142.4 183.7 M150 172.9 L157.4 183.9"/>
    <path pathLength="100" d="M176.2 132.8 C164.8 141 164.8 157 176.2 171.3 C187.6 157 187.6 141 176.2 132.8 Z"/>
    <path pathLength="100" d="M176.2 132.8 L176.2 171.3 M176.2 140 L168.6 147.1 M176.2 140 L184.6 147.7 M176.2 147.5 L168.8 157.1 M176.2 147.5 L183.6 156.7"/>
  </g>
  <circle class="eye-pupil" cx="150" cy="94.7" r="3.4" fill="currentColor"/>
</svg>'''
