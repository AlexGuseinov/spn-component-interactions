module sbox_RECTANGLE(input [3:0] a, output reg [3:0] b);
  always @(*) case(a)
    4'h0: b = 4'h6;
    4'h1: b = 4'h5;
    4'h2: b = 4'hC;
    4'h3: b = 4'hA;
    4'h4: b = 4'h1;
    4'h5: b = 4'hE;
    4'h6: b = 4'h7;
    4'h7: b = 4'h9;
    4'h8: b = 4'hB;
    4'h9: b = 4'h0;
    4'hA: b = 4'h3;
    4'hB: b = 4'hD;
    4'hC: b = 4'h8;
    4'hD: b = 4'hF;
    4'hE: b = 4'h4;
    4'hF: b = 4'h2;
    default: b = 4'h0;
  endcase
endmodule

module round_RECTANGLE_near_mds(input [63:0] x, output [63:0] y);
  wire [63:0] s;
  sbox_RECTANGLE u0(.a(x[63 -: 4]), .b(s[63 -: 4]));
  sbox_RECTANGLE u1(.a(x[59 -: 4]), .b(s[59 -: 4]));
  sbox_RECTANGLE u2(.a(x[55 -: 4]), .b(s[55 -: 4]));
  sbox_RECTANGLE u3(.a(x[51 -: 4]), .b(s[51 -: 4]));
  sbox_RECTANGLE u4(.a(x[47 -: 4]), .b(s[47 -: 4]));
  sbox_RECTANGLE u5(.a(x[43 -: 4]), .b(s[43 -: 4]));
  sbox_RECTANGLE u6(.a(x[39 -: 4]), .b(s[39 -: 4]));
  sbox_RECTANGLE u7(.a(x[35 -: 4]), .b(s[35 -: 4]));
  sbox_RECTANGLE u8(.a(x[31 -: 4]), .b(s[31 -: 4]));
  sbox_RECTANGLE u9(.a(x[27 -: 4]), .b(s[27 -: 4]));
  sbox_RECTANGLE u10(.a(x[23 -: 4]), .b(s[23 -: 4]));
  sbox_RECTANGLE u11(.a(x[19 -: 4]), .b(s[19 -: 4]));
  sbox_RECTANGLE u12(.a(x[15 -: 4]), .b(s[15 -: 4]));
  sbox_RECTANGLE u13(.a(x[11 -: 4]), .b(s[11 -: 4]));
  sbox_RECTANGLE u14(.a(x[7 -: 4]), .b(s[7 -: 4]));
  sbox_RECTANGLE u15(.a(x[3 -: 4]), .b(s[3 -: 4]));
  assign y[63 -: 4] = s[47 -: 4] ^ s[31 -: 4] ^ s[15 -: 4];
  assign y[47 -: 4] = s[63 -: 4] ^ s[31 -: 4] ^ s[15 -: 4];
  assign y[31 -: 4] = s[63 -: 4] ^ s[47 -: 4] ^ s[15 -: 4];
  assign y[15 -: 4] = s[63 -: 4] ^ s[47 -: 4] ^ s[31 -: 4];
  assign y[59 -: 4] = s[43 -: 4] ^ s[27 -: 4] ^ s[11 -: 4];
  assign y[43 -: 4] = s[59 -: 4] ^ s[27 -: 4] ^ s[11 -: 4];
  assign y[27 -: 4] = s[59 -: 4] ^ s[43 -: 4] ^ s[11 -: 4];
  assign y[11 -: 4] = s[59 -: 4] ^ s[43 -: 4] ^ s[27 -: 4];
  assign y[55 -: 4] = s[39 -: 4] ^ s[23 -: 4] ^ s[7 -: 4];
  assign y[39 -: 4] = s[55 -: 4] ^ s[23 -: 4] ^ s[7 -: 4];
  assign y[23 -: 4] = s[55 -: 4] ^ s[39 -: 4] ^ s[7 -: 4];
  assign y[7 -: 4] = s[55 -: 4] ^ s[39 -: 4] ^ s[23 -: 4];
  assign y[51 -: 4] = s[35 -: 4] ^ s[19 -: 4] ^ s[3 -: 4];
  assign y[35 -: 4] = s[51 -: 4] ^ s[19 -: 4] ^ s[3 -: 4];
  assign y[19 -: 4] = s[51 -: 4] ^ s[35 -: 4] ^ s[3 -: 4];
  assign y[3 -: 4] = s[51 -: 4] ^ s[35 -: 4] ^ s[19 -: 4];
endmodule
